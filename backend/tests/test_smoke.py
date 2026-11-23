"""End-to-end smoke test of the API in offline mode (no LLM key needed).
Run from backend/:  python -m pytest -q
"""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATA_DIR"] = _tmp
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["LLM_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
PROBLEM = ("Build a platform that helps farmers detect crop diseases from leaf photos and recommends treatments. "
           "Farmers should be able to upload images, get AI predictions, and track the health of their fields. "
           "The system must work on low-end mobile phones and support local languages.")


def _register(name):
    r = client.post("/api/auth/register", json={"name": name, "email": f"{name}@x.io", "password": "secret123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user"]["id"]


def test_full_flow():
    alice, alice_id = _register("alice")
    bob, bob_id = _register("bob")
    carol, _ = _register("carol")

    ws = client.post("/api/workspaces", headers=alice, json={"name": "AgriHack", "problem_statement": PROBLEM,
                                                             "hackathon_days": 3}).json()
    wid = ws["id"]
    for h in (bob, carol):
        assert client.post("/api/workspaces/join", headers=h, json={"invite_code": ws["invite_code"]}).status_code == 200

    client.put(f"/api/workspaces/{wid}/profile", headers=alice,
               json={"skills": ["React", "JavaScript", "Tailwind"], "experience": "intermediate"})
    client.put(f"/api/workspaces/{wid}/profile", headers=bob,
               json={"skills": ["Python", "PyTorch", "machine learning"], "experience": "advanced"})
    client.put(f"/api/workspaces/{wid}/profile", headers=carol,
               json={"skills": ["FastAPI", "PostgreSQL", "Docker", "AWS"], "experience": "beginner"})

    assert client.post(f"/api/workspaces/{wid}/generate", headers=bob).status_code == 403  # owner only
    r = client.post(f"/api/workspaces/{wid}/generate", headers=alice)
    assert r.status_code == 200, r.text
    detail = r.json()
    assert detail["blueprint"]["analysis"]["mvp_features"]
    assert detail["blueprint"]["modes"]["planner"] == "offline"
    roles = {m["name"]: m for m in detail["members"]}
    assert roles["alice"]["track"] == "frontend"
    assert roles["bob"]["track"] == "ai"
    assert all(m["role"] for m in detail["members"])

    tasks = client.get(f"/api/workspaces/{wid}/tasks", headers=bob, params={"mine": True}).json()
    assert tasks and all(t["assignee_id"] == bob_id for t in tasks)
    t = client.patch(f"/api/tasks/{tasks[0]['id']}", headers=bob, json={"status": "done"}).json()
    assert t["status"] == "done" and t["completed_at"]
    client.patch(f"/api/tasks/{tasks[1]['id']}", headers=bob, json={"status": "blocked", "blocker_note": "need API"})

    prog = client.post(f"/api/workspaces/{wid}/progress/analyze", headers=alice).json()
    assert prog["stats"]["done"] == 1 and prog["stats"]["blocked_count"] == 1
    assert prog["report"]["recommendations"]

    files = {"file": ("notes.md", b"# PyTorch\n\nUse transfer learning with ResNet for leaf disease classification.", "text/markdown")}
    d = client.post(f"/api/workspaces/{wid}/documents", headers=bob, files=files, data={"track": "ai"})
    assert d.status_code == 200 and d.json()["chunk_count"] >= 1, d.text

    msgs = client.post(f"/api/workspaces/{wid}/tutor/messages", headers=bob,
                       json={"content": "How do I classify leaf disease images with transfer learning?"}).json()
    assert msgs[1]["role"] == "assistant" and msgs[1]["sources"]
    assert any(s["source"] == "notes.md" for s in msgs[1]["sources"])

    with client.websocket_connect(f"/api/workspaces/{wid}/chat/ws?token={alice['Authorization'][7:]}") as sock:
        assert sock.receive_json()["type"] == "presence"
        sock.send_json({"content": "Let's go with FastAPI for the backend"})
        assert sock.receive_json()["message"]["content"].startswith("Let's go")
    s = client.post(f"/api/workspaces/{wid}/chat/summarize", headers=carol).json()
    assert "Decisions" in s["content"]

    assert client.get(f"/api/workspaces/{wid}", headers={"Authorization": "Bearer junk"}).status_code == 401
