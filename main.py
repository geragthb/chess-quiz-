import os
from pathlib import Path

from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, Team, GameResult, AnswerLog
from questions_loader import load_questions, save_questions, find_question, is_answer_correct

BASE_DIR = Path(__file__).parent
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

app = FastAPI(title="Шахматная своя игра")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_create_team(db: Session, name: str) -> Team:
    name = name.strip()
    if not name:
        raise HTTPException(400, "Название команды не может быть пустым")
    team = db.query(Team).filter(Team.name == name).first()
    if not team:
        team = Team(name=name)
        db.add(team)
        db.commit()
        db.refresh(team)
    return team


def team_score(db: Session, team_id: int) -> int:
    results = db.query(GameResult).filter(GameResult.team_id == team_id).all()
    return sum(r.score for r in results)


@app.on_event("startup")
def on_startup():
    init_db()


# ---------- Страницы ----------

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/start")
def start_game(team_name: str = Form(...), db: Session = Depends(get_db)):
    team = get_or_create_team(db, team_name)
    return RedirectResponse(f"/game/{team.id}", status_code=303)


@app.get("/game/{team_id}", response_class=HTMLResponse)
def game_page(request: Request, team_id: int, db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Команда не найдена")
    data = load_questions()
    return templates.TemplateResponse(
        "game.html",
        {"request": request, "team": team, "data": data},
    )


@app.get("/leaderboard", response_class=HTMLResponse)
def leaderboard_page(request: Request, db: Session = Depends(get_db)):
    teams = db.query(Team).all()
    rows = [{"name": t.name, "score": team_score(db, t.id)} for t in teams]
    rows.sort(key=lambda r: r["score"], reverse=True)
    return templates.TemplateResponse("leaderboard.html", {"request": request, "rows": rows})


# ---------- API для игры ----------

@app.get("/api/questions")
def api_questions():
    return load_questions()


@app.post("/api/answer")
def api_answer(payload: dict, db: Session = Depends(get_db)):
    """payload: {team_id, question_id, chosen}"""
    team_id = payload.get("team_id")
    question_id = payload.get("question_id")
    chosen = (payload.get("chosen") or "").strip()

    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Команда не найдена")

    data = load_questions()
    question = find_question(data, question_id)
    if not question:
        raise HTTPException(404, "Вопрос не найден")

    correct = question["a"]
    ok = is_answer_correct(chosen, question.get("keywords", []))
    is_correct = int(ok)

    db.add(AnswerLog(
        team_id=team_id,
        question_id=question_id,
        chosen=chosen,
        correct=correct,
        is_correct=is_correct,
    ))
    db.commit()

    return JSONResponse({
        "is_correct": bool(is_correct),
        "correct_answer": correct,
        "cost": question["p"],
    })


@app.post("/api/finish")
def api_finish(payload: dict, db: Session = Depends(get_db)):
    """payload: {team_id, score}"""
    team_id = payload.get("team_id")
    score = int(payload.get("score", 0))
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Команда не найдена")
    db.add(GameResult(team_id=team_id, score=score))
    db.commit()
    return {"status": "ok", "total": team_score(db, team_id)}


@app.get("/api/progress/{team_id}")
def api_progress(team_id: int, db: Session = Depends(get_db)):
    """Для админки: прогресс команды по логам"""
    logs = (
        db.query(AnswerLog)
        .filter(AnswerLog.team_id == team_id)
        .order_by(AnswerLog.answered_at)
        .all()
    )
    return {
        "team_id": team_id,
        "answers": [
            {
                "question_id": l.question_id,
                "chosen": l.chosen,
                "correct": l.correct,
                "is_correct": bool(l.is_correct),
            }
            for l in logs
        ],
        "score": team_score(db, team_id),
    }


# ---------- Админка ----------

def check_admin(password: str):
    if password != ADMIN_PASSWORD:
        raise HTTPException(401, "Неверный пароль")


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})


@app.post("/api/admin/login")
def admin_login(payload: dict):
    if payload.get("password") != ADMIN_PASSWORD:
        return JSONResponse({"ok": False}, status_code=401)
    return {"ok": True}


@app.get("/api/admin/questions")
def admin_get_questions(password: str):
    check_admin(password)
    return load_questions()


@app.post("/api/admin/questions")
def admin_save_questions(password: str, payload: dict):
    check_admin(password)
    save_questions(payload)
    return {"ok": True}


@app.get("/api/admin/teams")
def admin_teams(password: str, db: Session = Depends(get_db)):
    check_admin(password)
    teams = db.query(Team).all()
    return [{"id": t.id, "name": t.name, "score": team_score(db, t.id)} for t in teams]
