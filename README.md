# AI Powered Task Scheduler

An interview-friendly full-stack productivity app that uses machine learning to rank tasks and generate simple AI guidance for what to work on next.

## Overview

This project helps users:

- add tasks with a title, deadline, importance, and estimated effort
- predict task priority using a scikit-learn model
- view AI confidence, AI score, and explanation for each task
- manage tasks from a dashboard with completion and delete actions
- review upcoming work in a calendar-style layout
- get AI-generated focus recommendations from the backend

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: FastAPI
- Machine Learning: scikit-learn
- Model Persistence: joblib

## AI Features

The app is AI-powered in two layers:

1. Machine learning prediction

The model predicts whether a task is `High`, `Medium`, or `Low` priority using:

- importance
- estimated hours
- days remaining until deadline
- workload pressure
- title keyword signal

2. AI decision support

For every task, the backend also generates:

- priority confidence
- AI score out of 100
- human-readable reason for the priority
- suggested action for the user
- focus queue and alerts through the AI Insights panel

## Key Features

- Task input form for title, deadline, importance, and estimated hours
- AI priority prediction with color-coded priority badges
- Card-based dashboard for tasks
- Mark complete and delete task actions
- Calendar view grouped by deadline
- AI Focus Engine with alerts and recommended next tasks
- Dummy dataset training script for easy academic explanation

## Project Structure

```text
Task-Scheduler/
|-- app/
|   |-- main.py
|   |-- ml_utils.py
|   |-- schemas.py
|   `-- storage.py
|-- data/
|   `-- tasks.json
|-- model/
|   `-- .gitkeep
|-- scripts/
|   `-- train_model.py
|-- static/
|   |-- app.js
|   |-- index.html
|   `-- styles.css
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Setup

1. Create a virtual environment

```bash
python -m venv .venv
```

2. Activate it on Windows

```bash
.venv\Scripts\activate
```

3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Train the model

```bash
python scripts/train_model.py
```

5. Start the FastAPI app

```bash
uvicorn app.main:app --reload
```

6. Open the app in your browser

```text
http://127.0.0.1:8000
```

## API Endpoints

- `POST /predict_priority`
- `POST /add_task`
- `GET /tasks`
- `GET /ai_insights`
- `PATCH /tasks/{task_id}/complete`
- `DELETE /tasks/{task_id}`

## Interview Explanation

This project is simple enough for a BTech interview because the AI logic is easy to explain:

- the frontend collects task details
- the FastAPI backend sends task features to a trained scikit-learn model
- the model predicts the task priority
- the backend adds confidence, reasoning, and next-step suggestions
- the dashboard shows those outputs in a student-friendly way

So the project demonstrates both core web development and a practical machine learning workflow in one application.
