import json
from pathlib import Path

from app.schemas import TaskRecord


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TASKS_FILE = DATA_DIR / "tasks.json"


def ensure_data_store() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not TASKS_FILE.exists():
        TASKS_FILE.write_text("[]", encoding="utf-8")


def load_tasks() -> list[TaskRecord]:
    ensure_data_store()
    raw_tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return [TaskRecord(**task) for task in raw_tasks]


def save_tasks(tasks: list[TaskRecord]) -> None:
    ensure_data_store()
    serialized = [task.model_dump(mode="json") for task in tasks]
    TASKS_FILE.write_text(json.dumps(serialized, indent=2), encoding="utf-8")
