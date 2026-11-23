# Backend Guide: Python, FastAPI, SQLAlchemy, PostgreSQL

## FastAPI basics
Install: `pip install fastapi uvicorn[standard]`. Minimal app: `from fastapi import FastAPI; app = FastAPI(); @app.get("/health") def health(): return {"ok": True}`. Run with `uvicorn app.main:app --reload`. Interactive API docs are generated at http://localhost:8000/docs, which is the easiest way to share the API contract with the frontend team.

## Request and response models with Pydantic
Define schemas: `class TaskIn(BaseModel): title: str; priority: str = "medium"`. Use them as parameters: `@app.post("/tasks") def create(task: TaskIn): ...`. FastAPI validates input automatically and returns 422 with details when validation fails. Use `response_model=TaskOut` to control what is returned.

## Routers and project structure
Split endpoints by feature using `APIRouter(prefix="/api/tasks", tags=["tasks"])` and `app.include_router(router)`. A good layout: app/main.py, app/models.py (SQLAlchemy), app/schemas.py (Pydantic), app/routers/*.py, app/services/*.py for business logic.

## SQLAlchemy and PostgreSQL
Create the engine: `engine = create_engine("postgresql+psycopg2://user:pass@localhost:5432/db")` and `SessionLocal = sessionmaker(bind=engine)`. Define models with `class Task(Base): __tablename__ = "tasks"; id: Mapped[int] = mapped_column(primary_key=True)`. Provide a session per request with a dependency that yields `SessionLocal()` and closes it in `finally`, used as `db: Session = Depends(get_db)`. Create tables with `Base.metadata.create_all(engine)` or use Alembic migrations for schema changes. SQLite (`sqlite:///app.db`) is fine for local development.

## REST API design
Use nouns and HTTP verbs: GET /api/tasks (list), POST /api/tasks (create), GET /api/tasks/{id}, PATCH /api/tasks/{id} (partial update), DELETE /api/tasks/{id}. Return proper status codes: 201 created, 400 bad input, 401 unauthenticated, 403 forbidden, 404 not found. Raise errors with `raise HTTPException(404, "Task not found")`.

## JWT authentication
Hash passwords (never store plain text). On login, issue a token: `jwt.encode({"sub": str(user.id), "exp": expiry}, SECRET, algorithm="HS256")` using PyJWT. Protect routes with a dependency that reads the `Authorization: Bearer <token>` header via `HTTPBearer()`, decodes the token and loads the user, raising 401 if invalid.

## CORS
Browsers block cross-origin calls unless allowed: `app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])`.

## WebSockets in FastAPI
`@app.websocket("/ws") async def ws(websocket: WebSocket): await websocket.accept()` then loop on `await websocket.receive_json()` and `await websocket.send_json(data)`. Keep a connection manager (a set of sockets per room) to broadcast messages. Catch `WebSocketDisconnect` to clean up.

## Async vs sync endpoints
Use `async def` only when awaiting async libraries. Blocking code (requests, most DB drivers, LLM SDK calls) belongs in plain `def` endpoints, which FastAPI runs in a thread pool, or wrap it with `await run_in_threadpool(fn)`.

## Common backend bugs
- 422 Unprocessable Entity: the request body does not match the Pydantic schema; check field names and types.
- "relation does not exist": tables were not created; run create_all or migrations.
- DetachedInstanceError: accessing a lazy relationship after the session closed; load it inside the session.
- Environment variables not loaded: call python-dotenv `load_dotenv()` before reading os.getenv.
