const taskForm = document.getElementById("taskForm");
const taskList = document.getElementById("taskList");
const calendarView = document.getElementById("calendarView");
const formMessage = document.getElementById("formMessage");
const refreshBtn = document.getElementById("refreshBtn");
const taskCardTemplate = document.getElementById("taskCardTemplate");
const insightSummary = document.getElementById("insightSummary");
const alertList = document.getElementById("alertList");
const focusList = document.getElementById("focusList");
const productivityTip = document.getElementById("productivityTip");

const totalTasksEl = document.getElementById("totalTasks");
const completedTasksEl = document.getElementById("completedTasks");
const highPriorityTasksEl = document.getElementById("highPriorityTasks");
const avgConfidenceEl = document.getElementById("avgConfidence");

const priorityClassMap = {
  High: "high",
  Medium: "medium",
  Low: "low",
};

function parseDateValue(dateString) {
  const [year, month, day] = dateString.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function formatDate(dateString) {
  return parseDateValue(dateString).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function extractApiError(errorPayload, fallbackMessage) {
  if (typeof errorPayload?.detail === "string") {
    return errorPayload.detail;
  }

  if (Array.isArray(errorPayload?.detail) && errorPayload.detail.length > 0) {
    return errorPayload.detail[0]?.msg || fallbackMessage;
  }

  return fallbackMessage;
}

function showMessage(message, isError = false) {
  formMessage.textContent = message;
  formMessage.style.color = isError ? "#b42318" : "#596967";
}

function renderMetrics(tasks) {
  totalTasksEl.textContent = String(tasks.length);
  completedTasksEl.textContent = String(tasks.filter((task) => task.completed).length);
  highPriorityTasksEl.textContent = String(tasks.filter((task) => task.predicted_priority === "High").length);
  const averageConfidence = tasks.length
    ? Math.round(tasks.reduce((sum, task) => sum + task.priority_confidence, 0) / tasks.length * 100)
    : 0;
  avgConfidenceEl.textContent = `${averageConfidence}%`;
}

function renderTaskCards(tasks) {
  taskList.innerHTML = "";

  if (!tasks.length) {
    taskList.innerHTML = '<p class="empty-state">No tasks yet. Add your first task to see AI predictions.</p>';
    return;
  }

  tasks.forEach((task) => {
    const fragment = taskCardTemplate.content.cloneNode(true);
    const card = fragment.querySelector(".task-card");
    const title = fragment.querySelector(".task-title");
    const deadline = fragment.querySelector(".task-deadline");
    const badge = fragment.querySelector(".priority-badge");
    const hours = fragment.querySelector(".task-hours");
    const importance = fragment.querySelector(".task-importance");
    const confidence = fragment.querySelector(".task-confidence");
    const score = fragment.querySelector(".task-score");
    const status = fragment.querySelector(".task-status");
    const reason = fragment.querySelector(".task-reason");
    const action = fragment.querySelector(".task-action");
    const completeBtn = fragment.querySelector(".complete-btn");
    const deleteBtn = fragment.querySelector(".delete-btn");

    title.textContent = task.title;
    deadline.textContent = `Deadline: ${formatDate(task.deadline)}`;
    badge.textContent = task.predicted_priority;
    badge.classList.add(priorityClassMap[task.predicted_priority]);
    hours.textContent = `${task.estimated_hours} hrs`;
    importance.textContent = `Importance ${task.importance}/5`;
    confidence.textContent = `Confidence ${Math.round(task.priority_confidence * 100)}%`;
    score.textContent = `AI score ${task.ai_score}/100`;
    status.textContent = task.completed ? "Completed" : "Pending";
    reason.textContent = task.ai_reason;
    action.textContent = task.suggested_action;
    completeBtn.textContent = task.completed ? "Mark Pending" : "Mark Completed";

    if (task.completed) {
      card.classList.add("is-completed");
    }

    completeBtn.addEventListener("click", async () => {
      try {
        await toggleTaskCompletion(task.id);
        showMessage("Task status updated.");
      } catch (error) {
        showMessage(error.message, true);
      }
    });

    deleteBtn.addEventListener("click", async () => {
      try {
        await deleteTask(task.id);
        showMessage("Task deleted.");
      } catch (error) {
        showMessage(error.message, true);
      }
    });

    taskList.appendChild(fragment);
  });
}

function renderCalendar(tasks) {
  calendarView.innerHTML = "";

  if (!tasks.length) {
    calendarView.innerHTML = '<p class="empty-state">Upcoming tasks will appear here once you add them.</p>';
    return;
  }

  const groupedTasks = tasks.reduce((groups, task) => {
    const key = task.deadline;
    if (!groups[key]) {
      groups[key] = [];
    }
    groups[key].push(task);
    return groups;
  }, {});

  Object.keys(groupedTasks)
    .sort((a, b) => parseDateValue(a) - parseDateValue(b))
    .forEach((dateKey) => {
      const dayCard = document.createElement("article");
      dayCard.className = "calendar-day";

      const heading = document.createElement("h3");
      heading.textContent = formatDate(dateKey);
      dayCard.appendChild(heading);

      groupedTasks[dateKey].forEach((task) => {
        const taskRow = document.createElement("div");
        taskRow.className = "calendar-task";

        const dot = document.createElement("span");
        dot.className = `calendar-dot ${priorityClassMap[task.predicted_priority]}`;

        const label = document.createElement("span");
        label.textContent = `${task.title} (${task.completed ? "Completed" : task.predicted_priority})`;

        taskRow.appendChild(dot);
        taskRow.appendChild(label);
        dayCard.appendChild(taskRow);
      });

      calendarView.appendChild(dayCard);
    });
}

function renderInsights(data) {
  insightSummary.textContent = data.summary;
  productivityTip.textContent = data.productivity_tip;

  alertList.innerHTML = "";
  data.alerts.forEach((alert) => {
    const pill = document.createElement("span");
    pill.className = "alert-pill";
    pill.textContent = alert;
    alertList.appendChild(pill);
  });

  focusList.innerHTML = "";
  if (!data.focus_tasks.length) {
    focusList.innerHTML = '<p class="empty-state">No open tasks yet. Add one and the AI will rank it here.</p>';
    return;
  }

  data.focus_tasks.forEach((task, index) => {
    const item = document.createElement("article");
    item.className = "focus-item";
    item.innerHTML = `
      <strong>${index + 1}. ${task.title} (${task.predicted_priority})</strong>
      <p>${task.ai_reason} ${task.suggested_action}</p>
    `;
    focusList.appendChild(item);
  });
}

async function fetchTasks() {
  const response = await fetch("/tasks");
  if (!response.ok) {
    throw new Error("Unable to fetch tasks.");
  }

  const data = await response.json();
  const tasks = data.tasks || [];
  renderMetrics(tasks);
  renderTaskCards(tasks);
  renderCalendar(tasks);
}

async function fetchInsights() {
  const response = await fetch("/ai_insights");
  if (!response.ok) {
    throw new Error("Unable to fetch AI insights.");
  }

  const data = await response.json();
  renderInsights(data);
}

async function refreshAll() {
  await Promise.all([fetchTasks(), fetchInsights()]);
}

async function addTask(payload) {
  const response = await fetch("/add_task", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(extractApiError(error, "Unable to add task."));
  }
}

async function toggleTaskCompletion(taskId) {
  const response = await fetch(`/tasks/${taskId}/complete`, {
    method: "PATCH",
  });

  if (!response.ok) {
    throw new Error("Unable to update task.");
  }

  await refreshAll();
}

async function deleteTask(taskId) {
  const response = await fetch(`/tasks/${taskId}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    throw new Error("Unable to delete task.");
  }

  await refreshAll();
}

taskForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    title: document.getElementById("title").value.trim(),
    deadline: document.getElementById("deadline").value,
    importance: Number(document.getElementById("importance").value),
    estimated_hours: Number(document.getElementById("estimatedHours").value),
  };

  try {
    await addTask(payload);
    taskForm.reset();
    document.getElementById("importance").value = "3";
    document.getElementById("estimatedHours").value = "2";
    showMessage("Task added successfully.");
    await refreshAll();
  } catch (error) {
    showMessage(error.message, true);
  }
});

refreshBtn.addEventListener("click", async () => {
  try {
    await refreshAll();
    showMessage("Task list refreshed.");
  } catch (error) {
    showMessage(error.message, true);
  }
});

window.addEventListener("DOMContentLoaded", async () => {
  try {
    await refreshAll();
  } catch (error) {
    showMessage(error.message, true);
  }
});
