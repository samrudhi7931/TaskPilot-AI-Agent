from fastapi import FastAPI

from app.agent import run_task
from app.database import SessionLocal, TaskLog, init_db
from app.models import HistoryItem, TaskRequest, TaskResponse

app = FastAPI(title="TaskPilot — Multi-Tool AI Agent")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/task", response_model=TaskResponse)
def submit_task(request: TaskRequest):
    answer, steps = run_task(request.query)
    return TaskResponse(answer=answer, steps=steps)


@app.get("/history", response_model=list[HistoryItem])
def history(limit: int = 20):
    db = SessionLocal()
    try:
        logs = db.query(TaskLog).order_by(TaskLog.id.desc()).limit(limit).all()
        return [HistoryItem(id=l.id, query=l.user_query, answer=l.final_answer or "") for l in logs]
    finally:
        db.close()
