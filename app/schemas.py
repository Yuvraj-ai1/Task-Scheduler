from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


PriorityLabel = Literal["High", "Medium", "Low"]


class TaskInput(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    deadline: date
    importance: int = Field(..., ge=1, le=5)
    estimated_hours: float = Field(..., gt=0, le=100)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty.")
        return cleaned


class PriorityRequest(BaseModel):
    title: str = Field(default="", max_length=120)
    importance: int = Field(..., ge=1, le=5)
    estimated_hours: float = Field(..., gt=0, le=100)
    days_remaining: int = Field(..., ge=0, le=365)


class TaskRecord(TaskInput):
    id: str
    predicted_priority: PriorityLabel
    days_remaining: int = 0
    priority_confidence: float = 0.0
    ai_score: int = 0
    ai_reason: str = ""
    suggested_action: str = ""
    completed: bool = False


class PriorityResponse(BaseModel):
    predicted_priority: PriorityLabel
    confidence: float
    ai_score: int
    ai_reason: str
    suggested_action: str


class TaskListResponse(BaseModel):
    tasks: list[TaskRecord]


class AIInsightsResponse(BaseModel):
    summary: str
    alerts: list[str]
    productivity_tip: str
    focus_tasks: list[TaskRecord]
