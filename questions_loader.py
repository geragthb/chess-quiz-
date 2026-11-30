import json
import re
from pathlib import Path

QUESTIONS_FILE = Path(__file__).parent / "questions.js"


def _extract_js_object(text: str) -> str:
    """Достаёт содержимое module.exports = { ... };"""
    m = re.search(r"module\.exports\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not m:
        raise ValueError("Не найден module.exports = { ... } в questions.js")
    return m.group(1)


def _js_to_json(js: str) -> str:
    """Грубая, но рабочая конвертация JS-объекта в JSON."""
    # Убираем однострочные комментарии
    js = re.sub(r"//[^\n]*", "", js)
    # Ключи без кавычек (буквенные и числовые) -> в кавычки:
    # { p: ... } -> { "p": ... },  { 0: ... } -> { "0": ... }
    js = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*|\d+)\s*:", r'\1"\2":', js)
    # Одинарные кавычки -> двойные
    js = js.replace("'", '"')
    # Убираем висячие запятые перед } или ]
    js = re.sub(r",\s*([}\]])", r"\1", js)
    return js


def _is_question(obj) -> bool:
    return isinstance(obj, dict) and all(k in obj for k in ("p", "q", "a"))


def _is_theme_container(obj) -> bool:
    """Список вопросов или словарь {индекс: вопрос}."""
    if isinstance(obj, list):
        return bool(obj) and all(_is_question(x) for x in obj)
    if isinstance(obj, dict):
        return bool(obj) and all(_is_question(x) for x in obj.values())
    return False


def _flatten_categories(cats):
    """categories может быть ["a", "b", ...] или [["a", "b", ...]] — приводим к плоскому."""
    if len(cats) == 1 and isinstance(cats[0], list):
        return list(cats[0])
    return list(cats)


def normalize(raw: dict) -> dict:
    """Приводит данные к единому виду:
    {"categories": [...5 строк...], "questions": {tIdx: {qIdx: {p, q, a, keywords}}}}
    Поддерживает оба варианта исходника: с внешним уровнем-раундом (questions: {0: {0: [...]}})
    и без него (questions: {0: [...]}).
    """
    questions = raw.get("questions", {})
    vals = list(questions.values())
    # Если значения — не сами вопросы, а контейнеры тем, значит есть лишний внешний уровень
    if (vals and all(isinstance(v, dict) for v in vals)
            and not all(_is_question(v) for v in vals)
            and all(all(_is_theme_container(x) for x in v.values()) for v in vals)):
        questions = next(iter(questions.values()))

    themes = {}
    for t_idx_str, theme in questions.items():
        if isinstance(theme, list):
            if not all(_is_question(x) for x in theme):
                raise ValueError(f"Тема {t_idx_str}: в списке есть не-вопросы")
            themes[str(t_idx_str)] = {str(i): dict(x) for i, x in enumerate(theme)}
        elif isinstance(theme, dict):
            if all(_is_question(x) for x in theme.values()):
                themes[str(t_idx_str)] = {str(k): dict(x) for k, x in theme.items()}
            else:
                raise ValueError(f"Тема {t_idx_str}: неожиданная структура")
        else:
            raise ValueError(f"Тема {t_idx_str}: неожиданный тип {type(theme).__name__}")

    return {"categories": _flatten_categories(raw.get("categories", [])), "questions": themes}


def load_questions() -> dict:
    text = QUESTIONS_FILE.read_text(encoding="utf-8")
    obj = _extract_js_object(text)
    return normalize(json.loads(_js_to_json(obj)))


def save_questions(data: dict) -> None:
    """Сохраняем обратно в JS-формат (для админки)."""
    js = "module.exports = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"
    QUESTIONS_FILE.write_text(js, encoding="utf-8")


def flatten_questions(data: dict) -> list:
    """Превращает вложенную структуру в плоский список для удобства."""
    result = []
    categories = data.get("categories", [])
    questions = data.get("questions", {})
    for t_idx_str, theme in questions.items():
        t_idx = int(t_idx_str)
        topic_title = categories[t_idx] if t_idx < len(categories) else f"Тема {t_idx + 1}"
        for q_idx_str, question in theme.items():
            q_idx = int(q_idx_str)
            question = dict(question)
            question["theme_index"] = t_idx
            question["question_index"] = q_idx
            question["question_id"] = f"t{t_idx}_q{q_idx}"
            question["topic_title"] = topic_title
            result.append(question)
    return result


def find_question(data: dict, question_id: str):
    """Ищет вопрос по id вида 't2_q3'."""
    m = re.match(r"t(\d+)_q(\d+)$", question_id)
    if not m:
        return None
    t_idx, q_idx = m.group(1), m.group(2)
    theme = data.get("questions", {}).get(t_idx)
    if not theme:
        return None
    q = theme.get(q_idx)
    if not q:
        return None
    q = dict(q)
    q["question_id"] = question_id
    q["theme_index"] = int(t_idx)
    q["question_index"] = int(q_idx)
    return q


def is_answer_correct(chosen: str, keywords) -> bool:
    """Проверка по ключевым словам: любое вхождение (без учёта регистра)."""
    if not chosen:
        return False
    chosen_low = chosen.lower().strip()

    if isinstance(keywords, str):
        keywords = [keywords]

    for kw in keywords:
        if isinstance(kw, list):
            # AND-группа: все слова группы должны встретиться
            if all(str(k).lower() in chosen_low for k in kw):
                return True
        else:
            if str(kw).lower() in chosen_low:
                return True
    return False
