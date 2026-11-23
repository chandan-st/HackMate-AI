import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth, chat, tasks, tutor, workspaces

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
Base.metadata.create_all(bind=engine)

app = FastAPI(title="HackMate AI", version="1.0.0",
              description="GenAI-powered hackathon team assistant: planning agents, tutors, chat and progress.")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, workspaces.router, tasks.router, tutor.router, chat.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_enabled": settings.llm_enabled,
            "llm_model": settings.LLM_MODEL if settings.llm_enabled else None}
