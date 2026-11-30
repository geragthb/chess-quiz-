let password = "";
let questionsData = null;
const loginBlock = document.getElementById("login-block");
const adminPanel = document.getElementById("admin-panel");
const loginError = document.getElementById("login-error");
const teamsTableBody = document.querySelector("#teams-table tbody");
const progressView = document.getElementById("progress-view");
const questionsEditor = document.getElementById("questions-editor");

document.getElementById("login-btn").addEventListener("click", async () => {
  password = document.getElementById("admin-password").value;
  const res = await fetch("/api/admin/login", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password }),
  });
  if (res.ok) {
    loginBlock.classList.add("hidden");
    adminPanel.classList.remove("hidden");
    loadTeams();
    loadQuestions();
  } else loginError.classList.remove("hidden");
});

async function loadTeams() {
  const res = await fetch(`/api/admin/teams?password=${encodeURIComponent(password)}`);
  const teams = await res.json();
  teamsTableBody.innerHTML = "";
  teams.forEach((t) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${t.name}</td><td>${t.score}</td>
      <td><button class="btn small" data-id="${t.id}">Прогресс</button></td>`;
    tr.querySelector("button").addEventListener("click", () => showProgress(t.id));
    teamsTableBody.appendChild(tr);
  });
}

async function showProgress(teamId) {
  const res = await fetch(`/api/progress/${teamId}`);
  const data = await res.json();
  const lines = data.answers.map(a =>
    `${a.question_id}: ${a.is_correct ? "✅" : "❌"} (ответ: ${a.chosen || "—"})`);
  progressView.textContent = `Очки: ${data.score}\n\n` + (lines.join("\n") || "Пока нет ответов");
}

async function loadQuestions() {
  const res = await fetch(`/api/admin/questions?password=${encodeURIComponent(password)}`);
  questionsData = await res.json();
  renderQuestions();
}

function renderQuestions() {
  questionsEditor.innerHTML = "";
  const categories = questionsData.categories || [];
  const questions = questionsData.questions || {};

  Object.keys(questions).forEach((tIdx) => {
    const h = document.createElement("h3");
    h.textContent = categories[Number(tIdx)] || `Тема ${Number(tIdx) + 1}`;
    questionsEditor.appendChild(h);

    const theme = questions[tIdx];
    Object.keys(theme).forEach((qIdx) => {
      const q = theme[qIdx];
      const wrap = document.createElement("div");
      wrap.className = "q-edit";
      wrap.innerHTML = `
        <label>Стоимость</label>
        <input type="number" value="${q.p}" data-field="p">
        <label>Текст вопроса</label>
        <textarea data-field="q">${q.q}</textarea>
        <label>Правильный ответ (для показа)</label>
        <input type="text" value="${q.a}" data-field="a">
        <label>Ключевые слова (через запятую; группа «все сразу» — через +)</label>
        <input type="text" value="${(q.keywords || []).map(k => Array.isArray(k) ? k.join("+") : k).join(", ")}" data-field="keywords">
      `;
      wrap.querySelectorAll("[data-field]").forEach((input) => {
        input.addEventListener("input", () => {
          const field = input.dataset.field;
          if (field === "p") q.p = parseInt(input.value) || 0;
          else if (field === "keywords") {
            q.keywords = input.value.split(",").map(s => s.trim()).filter(Boolean)
              .map(s => s.includes("+") ? s.split("+").map(x => x.trim()) : s);
          } else q[field] = input.value;
        });
      });
      questionsEditor.appendChild(wrap);
    });
  });
}

document.getElementById("save-questions").addEventListener("click", async () => {
  const res = await fetch(`/api/admin/questions?password=${encodeURIComponent(password)}`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(questionsData),
  });
  alert(res.ok ? "Сохранено" : "Ошибка сохранения");
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
    tab.classList.add("active");
    const name = tab.dataset.tab;
    document.getElementById("tab-teams").classList.toggle("hidden", name !== "teams");
    document.getElementById("tab-questions").classList.toggle("hidden", name !== "questions");
  });
});
