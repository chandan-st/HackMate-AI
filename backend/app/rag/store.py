"""RAG knowledge store: text extraction -> chunking -> embeddings -> FAISS index -> retrieval.

One index per workspace plus a global index of built-in learning material (app/knowledge/*.md).
Embeddings come from Sentence Transformers when installed, otherwise from a hashing embedder.
"""
import hashlib
import json
import logging
import re
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..config import BASE_DIR, settings

log = logging.getLogger("hackmate.rag")
INDEX_DIR = settings.DATA_DIR / "indexes"
INDEX_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_DIR = BASE_DIR / "app" / "knowledge"
_lock = threading.Lock()

try:
    import faiss  # type: ignore
except ImportError:  # pragma: no cover
    faiss = None
    log.warning("faiss not installed; using numpy brute-force search")


# ---------- Embeddings ----------
class HashingEmbedder:
    """Dependency-free fallback: hashed unigrams + bigrams, L2-normalised (cosine via inner product)."""

    name = "hashing-512"
    dim = 512

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, t in enumerate(texts):
            toks = re.findall(r"[a-z0-9]+", t.lower())
            for tok in toks + [a + "_" + b for a, b in zip(toks, toks[1:])]:
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                out[i, h % self.dim] += 1.0 if h & 1 else -1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-9)


class STEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)
        self.name = model_name
        self.dim = self.model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.model.encode(texts, normalize_embeddings=True), dtype="float32")


@lru_cache(maxsize=1)
def get_embedder():
    try:
        emb = STEmbedder(settings.EMBEDDING_MODEL)
        log.info("Using Sentence Transformers embedder %s", emb.name)
        return emb
    except Exception as exc:
        log.info("Sentence Transformers unavailable (%s); using hashing embedder", type(exc).__name__)
        return HashingEmbedder()


# ---------- Extraction & chunking ----------
def extract_text(filename: str, data: bytes) -> str:
    if filename.lower().endswith(".pdf"):
        import fitz  # PyMuPDF

        with fitz.open(stream=data, filetype="pdf") as doc:
            return "\n".join(page.get_text() for page in doc)
    return data.decode("utf-8", errors="ignore")


def chunk_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        if len(cur) + len(p) + 2 <= size:
            cur = f"{cur}\n\n{p}" if cur else p
            continue
        if cur:
            chunks.append(cur)
        while len(p) > size:  # split very long paragraphs with overlap
            chunks.append(p[:size])
            p = p[size - overlap :]
        cur = (chunks[-1][-overlap:] + "\n\n" + p) if chunks and overlap else p
    if cur:
        chunks.append(cur)
    return chunks


# ---------- Index ----------
class VectorIndex:
    def __init__(self, key: str):
        self.key = key
        self.meta_path = INDEX_DIR / f"{key}.json"
        self.vec_path = INDEX_DIR / f"{key}.npy"
        self.chunks: list[dict] = []  # {text, source, track, doc_id}
        self.vectors: np.ndarray | None = None
        self.embedder_name = ""
        self._faiss = None
        self._load()

    def _load(self):
        if self.meta_path.exists():
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
            self.chunks, self.embedder_name = meta["chunks"], meta["embedder"]
            if self.vec_path.exists():
                self.vectors = np.load(self.vec_path)
        emb = get_embedder()
        if self.chunks and (self.embedder_name != emb.name or self.vectors is None or len(self.vectors) != len(self.chunks)):
            log.info("Re-embedding index %s with %s", self.key, emb.name)
            self.vectors = emb.encode([c["text"] for c in self.chunks])
            self.embedder_name = emb.name
            self._save()
        self._rebuild_faiss()

    def _rebuild_faiss(self):
        self._faiss = None
        if faiss is not None and self.vectors is not None and len(self.vectors):
            idx = faiss.IndexFlatIP(self.vectors.shape[1])
            idx.add(self.vectors)
            self._faiss = idx

    def _save(self):
        self.meta_path.write_text(json.dumps({"embedder": self.embedder_name, "chunks": self.chunks}), encoding="utf-8")
        if self.vectors is not None:
            np.save(self.vec_path, self.vectors)

    def add(self, chunks: list[dict]):
        if not chunks:
            return
        emb = get_embedder()
        vecs = emb.encode([c["text"] for c in chunks])
        self.chunks += chunks
        self.vectors = vecs if self.vectors is None else np.vstack([self.vectors, vecs])
        self.embedder_name = emb.name
        self._save()
        self._rebuild_faiss()

    def search(self, query: str, k: int = 4, tracks: set[str] | None = None) -> list[dict]:
        if not self.chunks:
            return []
        q = get_embedder().encode([query])
        n = min(len(self.chunks), k * 4)
        if self._faiss is not None:
            scores, ids = self._faiss.search(q, n)
            pairs = zip(scores[0].tolist(), ids[0].tolist())
        else:
            sims = (self.vectors @ q[0]).tolist()
            pairs = sorted(((s, i) for i, s in enumerate(sims)), reverse=True)[:n]
        out = []
        for score, i in pairs:
            if i < 0:
                continue
            c = self.chunks[i]
            if tracks and c.get("track", "general") not in tracks:
                continue
            out.append({**c, "score": round(float(score), 3)})
            if len(out) >= k:
                break
        return out


_indexes: dict[str, VectorIndex] = {}


def _index(key: str) -> VectorIndex:
    with _lock:
        if key not in _indexes:
            _indexes[key] = VectorIndex(key)
        return _indexes[key]


def workspace_index(workspace_id: int) -> VectorIndex:
    return _index(f"ws_{workspace_id}")


def global_index() -> VectorIndex:
    idx = _index("global")
    if not idx.chunks:
        chunks = []
        for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            track = path.stem
            for text in chunk_text(path.read_text(encoding="utf-8")):
                chunks.append({"text": text, "source": f"HackMate guide: {track}", "track": track, "doc_id": None})
        with _lock:
            idx.add(chunks)
    return idx


def ingest_document(workspace_id: int, doc_id: int, filename: str, data: bytes, track: str) -> int:
    text = extract_text(filename, data)
    chunks = [{"text": c, "source": filename, "track": track, "doc_id": doc_id} for c in chunk_text(text)]
    idx = workspace_index(workspace_id)
    with _lock:
        idx.add(chunks)
    return len(chunks)


def retrieve(workspace_id: int, query: str, track: str | None, k: int = 4) -> list[dict]:
    tracks = {track, "general"} if track else None
    hits = workspace_index(workspace_id).search(query, k, tracks) + global_index().search(query, k, tracks)
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:k]
