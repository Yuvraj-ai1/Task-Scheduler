from __future__ import annotations

from datetime import date
from pathlib import Path
import random
from typing import TypedDict

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.schemas import PriorityLabel


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "model"
MODEL_PATH = MODEL_DIR / "task_priority_model.joblib"

KEYWORD_WEIGHTS = {
    "exam": 2.4,
    "interview": 2.2,
    "submission": 2.0,
    "project": 1.8,
    "presentation": 1.7,
    "demo": 1.8,
    "client": 1.8,
    "report": 1.4,
    "assignment": 1.5,
    "viva": 1.8,
    "urgent": 2.3,
    "meeting": 1.0,
    "practice": 0.4,
    "reading": 0.2,
    "notes": 0.1,
    "cleanup": -0.2,
}

HIGH_SIGNAL_TITLES = [
    "Exam revision plan",
    "Project submission deck",
    "Client demo preparation",
    "Interview practice session",
    "Final report submission",
    "Assignment presentation",
    "Viva preparation notes",
]

MEDIUM_SIGNAL_TITLES = [
    "Lab record update",
    "Weekly meeting summary",
    "Research article reading",
    "Coding practice task",
    "Documentation cleanup",
    "Design draft review",
]

LOW_SIGNAL_TITLES = [
    "Organize notes folder",
    "Rename project files",
    "Desk cleanup routine",
    "Read optional article",
    "Sort screenshots",
]


class PredictionDetails(TypedDict):
    predicted_priority: PriorityLabel
    confidence: float
    ai_score: int
    ai_reason: str
    suggested_action: str


def keyword_signal_from_title(title: str) -> float:
    lowered_title = title.lower()
    signal = 0.0
    for keyword, weight in KEYWORD_WEIGHTS.items():
        if keyword in lowered_title:
            signal += weight
    return max(min(signal, 4.0), -0.5)


def build_feature_row(title: str, importance: int, estimated_hours: float, days_remaining: int) -> list[float]:
    safe_days = max(days_remaining, 1)
    urgency_ratio = round(estimated_hours / safe_days, 2)
    deadline_pressure = 1.0 if days_remaining <= 2 else 0.55 if days_remaining <= 7 else 0.1
    title_signal = keyword_signal_from_title(title)
    return [
        float(importance),
        float(estimated_hours),
        float(days_remaining),
        float(urgency_ratio),
        float(title_signal),
        float(deadline_pressure),
    ]


def generate_dummy_title(label_bucket: str) -> str:
    if label_bucket == "high":
        return random.choice(HIGH_SIGNAL_TITLES)
    if label_bucket == "medium":
        return random.choice(MEDIUM_SIGNAL_TITLES)
    return random.choice(LOW_SIGNAL_TITLES)


def calculate_days_remaining(deadline: date) -> int:
    return max((deadline - date.today()).days, 0)


def generate_dummy_dataset(total_rows: int = 320, seed: int = 42) -> tuple[list[list[float]], list[str]]:
    random.seed(seed)
    features: list[list[float]] = []
    labels: list[str] = []

    for _ in range(total_rows):
        importance = random.randint(1, 5)
        estimated_hours = round(random.uniform(1, 20), 1)
        days_remaining = random.randint(0, 30)
        title_bucket = random.choices(
            population=["high", "medium", "low"],
            weights=[0.34, 0.43, 0.23],
            k=1,
        )[0]
        title = generate_dummy_title(title_bucket)
        title_signal = keyword_signal_from_title(title)
        urgency_ratio = estimated_hours / max(days_remaining, 1)

        urgency_bonus = 2.6 if days_remaining <= 2 else 1.2 if days_remaining <= 6 else 0.0
        workload_bonus = 1.1 if estimated_hours >= 10 else 0.4 if estimated_hours >= 5 else 0.0
        score = (
            importance * 1.35
            + urgency_bonus
            + workload_bonus
            + min(urgency_ratio, 4.5) * 0.6
            + title_signal
            + random.uniform(-0.4, 0.4)
        )

        if score >= 9.2:
            label = "High"
        elif score >= 5.4:
            label = "Medium"
        else:
            label = "Low"

        features.append(build_feature_row(title, importance, estimated_hours, days_remaining))
        labels.append(label)

    return features, labels


def train_and_save_model() -> dict[str, float]:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    features, labels = generate_dummy_dataset()
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000)),
        ]
    )
    pipeline.fit(x_train, y_train)

    predictions = pipeline.predict(x_test)
    accuracy = accuracy_score(y_test, predictions)

    joblib.dump(pipeline, MODEL_PATH)
    return {"accuracy": float(accuracy)}


def load_or_train_model() -> Pipeline:
    if not MODEL_PATH.exists():
        train_and_save_model()
    return joblib.load(MODEL_PATH)


def build_ai_score(
    title: str,
    importance: int,
    estimated_hours: float,
    days_remaining: int,
    predicted_priority: PriorityLabel,
    confidence: float,
) -> int:
    title_signal = max(keyword_signal_from_title(title), 0)
    time_pressure = max(12 - days_remaining, 0)
    raw_score = (
        importance * 11
        + min(estimated_hours, 18) * 2.8
        + time_pressure * 3.4
        + title_signal * 8
        + confidence * 14
    )
    if predicted_priority == "High":
        raw_score += 12
    elif predicted_priority == "Medium":
        raw_score += 5
    return min(max(int(round(raw_score)), 0), 100)


def build_ai_reason(title: str, importance: int, estimated_hours: float, days_remaining: int) -> str:
    reasons: list[str] = []
    if days_remaining <= 2:
        reasons.append("the deadline is very close")
    elif days_remaining <= 7:
        reasons.append("the deadline is coming up this week")

    if importance >= 4:
        reasons.append("you marked it as highly important")

    if estimated_hours >= 8:
        reasons.append("it needs a large work effort")

    if keyword_signal_from_title(title) >= 1.5:
        reasons.append("the title suggests a high-stakes deliverable")

    if not reasons:
        reasons.append("it has a manageable deadline and workload")

    return "AI picked this because " + " and ".join(reasons[:2]) + "."


def build_suggested_action(predicted_priority: PriorityLabel, estimated_hours: float, days_remaining: int) -> str:
    if predicted_priority == "High" and estimated_hours >= 6:
        return "Start today and split it into smaller work blocks."
    if predicted_priority == "High":
        return "Finish this before medium-priority tasks if possible."
    if predicted_priority == "Medium" and days_remaining <= 5:
        return "Schedule a focused session within the next 24 hours."
    if predicted_priority == "Medium":
        return "Keep steady progress so it does not become urgent later."
    return "Use an open time slot for this after urgent work is done."


def predict_priority_details(
    title: str,
    importance: int,
    estimated_hours: float,
    days_remaining: int,
) -> PredictionDetails:
    model = load_or_train_model()
    feature_row = build_feature_row(title, importance, estimated_hours, days_remaining)
    prediction = model.predict([feature_row])[0]
    probabilities = model.predict_proba([feature_row])[0]
    confidence = float(max(probabilities))
    predicted_priority: PriorityLabel = prediction  # type: ignore[assignment]
    ai_score = build_ai_score(
        title,
        importance,
        estimated_hours,
        days_remaining,
        predicted_priority,
        confidence,
    )
    return {
        "predicted_priority": predicted_priority,
        "confidence": confidence,
        "ai_score": ai_score,
        "ai_reason": build_ai_reason(title, importance, estimated_hours, days_remaining),
        "suggested_action": build_suggested_action(predicted_priority, estimated_hours, days_remaining),
    }


def predict_priority(title: str, importance: int, estimated_hours: float, days_remaining: int) -> PriorityLabel:
    details = predict_priority_details(title, importance, estimated_hours, days_remaining)
    return details["predicted_priority"]
