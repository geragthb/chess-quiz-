const state = { score: 0, answered: new Set(), current: null, total: 0 };

const board = document.getElementById("board");
const modal = document.getElementById("modal");
const modalCost = document.getElementById("modal-cost");
const modalQuestion = document.getElementById("modal-question");
const answerInput = document.getElementById("answer-input");
const submitBtn = document.getElementById("submit-answer");
const closeBtn = document.getElementById("close-modal");
const feedback = document.getElementById("feedback");
const scoreEl = document.getElementById("score");

function buildBoard() {
  const categories = window.DATA.categories || [];
  const questions = window.DATA.questions || {};

  Object.keys(questions).forEach((tIdx) => {
    const col = document.createElement("div");
    col.className = "board-col";

    const head = document.createElement("div");
    head.className = "board-head";
    head.textContent = categories[Number(tIdx)] || `Тема ${Number(tIdx) + 1}`;
    col.appendChild(head);

    const theme = questions[tIdx];
    Object.keys(theme).forEach((qIdx) => {
      const q = theme[qIdx];
      state.total += 1;
      const cell = document.createElement("button");
      cell.className = "cell";
      cell.textContent = q.p;
      cell.dataset.qid = `t${tIdx}_q${qIdx}`;
      cell.dataset.p = q.p;
      cell.dataset.q = q.q;
      cell.addEventListener("click", () => openQuestion(cell));
      col.appendChild(cell);
    });

    board.appendChild(col);
  });
}

function openQuestion(cell) {
  if (cell.disabled) return;
  state.current = cell;
  modalCost.textContent = `${cell.dataset.p} очков`;
  modalQuestion.textContent = cell.dataset.q;
  answerInput.value = "";
  answerInput.disabled = false;
  submitBtn.classList.remove("hidden");
  closeBtn.classList.add("hidden");
  feedback.classList.add("hidden");
  modal.classList.remove("hidden");
  answerInput.focus();
}

async function submitAnswer() {
  const cell = state.current;
  if (!cell) return;
  const chosen = answerInput.value.trim();
  if (!chosen) return;

  const res = await fetch("/api/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      team_id: window.TEAM_ID,
      question_id: cell.dataset.qid,
      chosen,
    }),
  });
  const data = await res.json();

  state.answered.add(cell.dataset.qid);
  if (data.is_correct) {
    state.score += data.cost;
    scoreEl.textContent = state.score;
    feedback.textContent = `✅ Верно! +${data.cost}`;
    feedback.className = "feedback correct";
  } else {
    feedback.textContent = `❌ Неверно. Правильный ответ: ${data.correct_answer}`;
    feedback.className = "feedback wrong";
  }
  feedback.classList.remove("hidden");
  answerInput.disabled = true;
  submitBtn.classList.add("hidden");
  closeBtn.classList.remove("hidden");

  cell.classList.add("done");
  cell.disabled = true;
}

async function finishIfDone() {
  if (state.answered.size < state.total) return;
  await fetch("/api/finish", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ team_id: window.TEAM_ID, score: state.score }),
  });
  window.location.href = "/leaderboard";
}

submitBtn.addEventListener("click", submitAnswer);
answerInput.addEventListener("keydown", (e) => { if (e.key === "Enter") submitAnswer(); });
closeBtn.addEventListener("click", () => {
  modal.classList.add("hidden");
  state.current = null;
  finishIfDone();
});

buildBoard();
