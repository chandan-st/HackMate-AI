# AI/ML Guide: LLMs, LangChain, LangGraph, RAG

## Calling a hosted Llama 3 model
Many providers (Groq, Together, Ollama locally) expose an OpenAI-compatible API. With LangChain: `from langchain_openai import ChatOpenAI; llm = ChatOpenAI(model="llama-3.3-70b-versatile", base_url="https://api.groq.com/openai/v1", api_key=KEY)`. Call `llm.invoke([("system", "You are..."), ("human", question)]).content`. Keep the API key in an environment variable, never in code.

## Prompt engineering essentials
Give the model a role, the task, the context and the output format. Use delimiters for input data. Show one example output when format matters. Lower temperature (0-0.3) for extraction and planning, higher (0.7) for creative text. Iterate on 5-10 real examples and keep the best prompt in version control.

## Structured outputs
Define a Pydantic model `class Plan(BaseModel): tasks: list[str]; risk: str` and call `llm.with_structured_output(Plan).invoke(prompt)` to get a validated object. If a model does not support tool calling, ask for JSON matching the schema and parse it with `Plan.model_validate(json.loads(text))`, with a retry on failure.

## Multi-agent workflows with LangGraph
Define a shared state (TypedDict), write one function per agent that reads state and returns updates, then wire them: `g = StateGraph(State); g.add_node("analyze", analyze); g.add_node("plan", plan); g.add_edge(START, "analyze"); g.add_edge("analyze", "plan"); g.add_edge("plan", END); app = g.compile(); app.invoke({"problem": text})`. Conditional edges (`add_conditional_edges`) let agents loop or branch, e.g. re-plan when validation fails.

## Retrieval-Augmented Generation (RAG)
1) Extract text (PyMuPDF for PDFs: `fitz.open(path)` then `page.get_text()`). 2) Split into overlapping chunks of ~500-1000 characters. 3) Embed chunks with Sentence Transformers: `SentenceTransformer("all-MiniLM-L6-v2").encode(chunks, normalize_embeddings=True)`. 4) Store vectors in FAISS: `index = faiss.IndexFlatIP(dim); index.add(vectors)`. 5) At query time embed the question and `index.search(q, k)`. 6) Put the top chunks in the prompt with source labels and instruct the model to answer from them and cite sources.

## Choosing embeddings and chunk sizes
all-MiniLM-L6-v2 (384 dims) is fast and good enough for hackathons. Normalised vectors + inner product equals cosine similarity. Smaller chunks give precise matches; larger chunks give more context. Use 10-20% overlap so sentences are not cut off.

## Integrating AI into the backend
Wrap all LLM calls in one service module with timeouts, retries and a fallback. Expose them through FastAPI endpoints so the frontend never sees API keys. Cache expensive results. Log prompts and outputs during development to debug quality issues.

## Evaluating AI features
Create a small test set of realistic inputs with expected properties. Check format validity, relevance and hallucinations. Track latency; streaming responses improve perceived speed in chat UIs.

## Common AI bugs
- Model returns invalid JSON: use structured output/tool calling or a JSON-repair retry.
- Context length exceeded: retrieve fewer/smaller chunks or summarise history.
- Rate limit (429): add exponential backoff and reduce parallel calls.
- Hallucinated facts: ground answers in retrieved context and tell the model to say "I don't know".
