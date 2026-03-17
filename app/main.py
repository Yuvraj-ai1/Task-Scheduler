from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ml_utils import calculate_days_remaining, load_or_train_model, predict_priority_details
from app.schemas import AIInsightsResponse, PriorityRequest, PriorityResponse, TaskInput, TaskListResponse, TaskRecord
from app.storage import load_tasks, save_tasks


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

@asynccontextmanager
async def lifespan(_: FastAPI):
    load_or_train_model()
    load_tasks()
    yield


app = FastAPI(title="AI Powered Task Scheduler", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def build_task_record(
    *,
    task_id: str,
    title: str,
    deadline,
    importance: int,
    estimated_hours: float,
    completed: bool,
) -> TaskRecord:
    days_remaining = calculate_days_remaining(deadline)
    details = predict_priority_details(title, importance, estimated_hours, days_remaining)
    return TaskRecord(
        id=task_id,
        title=title,
        deadline=deadline,
        importance=importance,
        estimated_hours=estimated_hours,
        predicted_priority=details["predicted_priority"],
        days_remaining=days_remaining,
        priority_confidence=details["confidence"],
        ai_score=details["ai_score"],
        ai_reason=details["ai_reason"],
        suggested_action=details["suggested_action"],
        completed=completed,
    )


def refresh_task(task: TaskRecord) -> TaskRecord:
    return build_task_record(
        task_id=task.id,
        title=task.title,
        deadline=task.deadline,
        importance=task.importance,
        estimated_hours=task.estimated_hours,
        completed=task.completed,
    )


def build_ai_insights(tasks: list[TaskRecord]) -> AIInsightsResponse:
    open_tasks = [task for task in tasks if not task.completed]
    focus_tasks = sorted(open_tasks, key=lambda task: (-task.ai_score, task.deadline))[:3]

    urgent_count = sum(task.days_remaining <= 2 for task in open_tasks)
    heavy_soon_hours = sum(task.estimated_hours for task in open_tasks if task.days_remaining <= 3)
    alerts: list[str] = []
    if urgent_count:
        alerts.append(f"{urgent_count} task(s) need attention within the next 2 days.")
    if heavy_soon_hours >= 8:
        alerts.append(f"You have {heavy_soon_hours:.1f} hours of work due soon, so start long tasks early.")
    if not alerts:
        alerts.append("Your workload looks balanced right now.")

    if focus_tasks:
        summary = f"AI recommends focusing on {focus_tasks[0].title} first because it has the strongest urgency and impact score."
    else:
        summary = "Add tasks and the AI will build a recommended focus queue for you."

    productivity_tip = (
        "Complete one high-priority task before switching to medium-priority work to reduce context switching."
        if urgent_count
        else "Use the AI score to batch medium tasks together and save low-priority work for free slots."
    )

    return AIInsightsResponse(
        summary=summary,
        alerts=alerts,
        productivity_tip=productivity_tip,
        focus_tasks=focus_tasks,
    )


@app.get("/", response_class=FileResponse)
def serve_home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/predict_priority", response_model=PriorityResponse)
def predict_priority_endpoint(payload: PriorityRequest) -> PriorityResponse:
    details = predict_priority_details(
        payload.title,
        payload.importance,
        payload.estimated_hours,
        payload.days_remaining,
    )
    return PriorityResponse(
        predicted_priority=details["predicted_priority"],
        confidence=details["confidence"],
        ai_score=details["ai_score"],
        ai_reason=details["ai_reason"],
        suggested_action=details["suggested_action"],
    )


@app.post("/add_task", response_model=TaskRecord)
def add_task(task: TaskInput) -> TaskRecord:
    tasks = load_tasks()
    new_task = build_task_record(
        task_id=str(uuid4()),
        title=task.title,
        deadline=task.deadline,
        importance=task.importance,
        estimated_hours=task.estimated_hours,
        completed=False,
    )
    tasks.append(new_task)
    save_tasks(tasks)
    return new_task


@app.get("/tasks", response_model=TaskListResponse)
def get_tasks() -> TaskListResponse:
    tasks = [refresh_task(task) for task in load_tasks()]
    sorted_tasks = sorted(tasks, key=lambda item: (item.completed, -item.ai_score, item.deadline))
    return TaskListResponse(tasks=sorted_tasks)


@app.get("/ai_insights", response_model=AIInsightsResponse)
def get_ai_insights() -> AIInsightsResponse:
    tasks = [refresh_task(task) for task in load_tasks()]
    return build_ai_insights(tasks)


@app.patch("/tasks/{task_id}/complete", response_model=TaskRecord)
def mark_task_completed(task_id: str) -> TaskRecord:
    tasks = [refresh_task(task) for task in load_tasks()]
    for task in tasks:
        if task.id == task_id:
            task.completed = not task.completed
            save_tasks(tasks)
            return task
    raise HTTPException(status_code=404, detail="Task not found.")


@app.delete("/tasks/{task_id}")
def delete_task(task_id: str) -> dict[str, str]:
    tasks = load_tasks()
    updated_tasks = [task for task in tasks if task.id != task_id]
    if len(updated_tasks) == len(tasks):
        raise HTTPException(status_code=404, detail="Task not found.")
    save_tasks(updated_tasks)
    return {"message": "Task deleted successfully."}
