# Шахматная своя игра

Сетевая викторина в формате «Своей игры» по шахматам.
5 тем × 5 вопросов, рейтинг команд, админка ведущего.

## Стек
Python 3.10+, FastAPI, SQLite, HTML/JS (без фреймворков).
Вопросы хранятся в `questions.js` (поля `p/q/a/keywords`), редактируются через админку.

## Локальный запуск (игра по Wi-Fi с телефонов)

1. Установи Python 3.10+.
2. В папке проекта выполни:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/Mac:
   source venv/bin/activate

   pip install -r requirements.txt
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```
3. Открой на компьютере: http://127.0.0.1:8000
4. Узнай IP компьютера в локальной сети (`ipconfig` на Windows, `ifconfig` на Linux/Mac).
5. Игроки с телефонов (в той же Wi-Fi) заходят: `http://<IP>:8000`

## Админка ведущего

- URL: `/admin`
- Пароль по умолчанию: `admin123`
- Сменить: задай переменную окружения `ADMIN_PASSWORD` перед запуском.
- В админке: прогресс команд (кто на каком вопросе, что ответил) и редактор вопросов
  (стоимость, текст, ответ, ключевые слова). Сохранение перезаписывает `questions.js`.

## Деплой на Render (бесплатно, нужен GitHub)

1. Убедись, что код загружен в публичный репозиторий GitHub.
2. Зарегистрируйся на render.com → «New +» → «Web Service».
3. Подключи GitHub-репозиторий (Render попросит дать доступ к репозиториям).
4. Настройки:
   - Environment: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Environment Variable: `ADMIN_PASSWORD` = твой пароль
5. Нажми «Deploy Web Service». Через 2–3 минуты получишь ссылку вида `https://<имя-проекта>.onrender.com`.

⚠️ На бесплатном тарифе Render сервис засыпает после ~15 минут простоя (просыпается
около минуты при следующем заходе), а файл SQLite сбрасывается при каждом перезапуске.
Для учебной игры это нормально: рейтинг живёт, пока сервис активен.

## Структура проекта

```
main.py              — FastAPI-приложение (страницы, API, админка)
database.py          — модели SQLite (Team, GameResult, AnswerLog)
questions_loader.py  — парсер questions.js, нормализация, проверка ответов по ключевым словам
questions.js         — вопросы (categories + questions, поля p/q/a/keywords)
requirements.txt     — зависимости
templates/           — HTML-шаблоны (index, game, leaderboard, admin)
static/              — CSS, JS (app.js, admin.js)
```

## Как играть

1. Игрок вводит название команды → начинает проход.
2. Выбирает вопрос на табло, вводит ответ.
3. Ответ засчитывается по ключевым словам (регистр не важен).
4. Неверный ответ — очки не снимаются, показывается правильный.
5. После всех вопросов результат сохраняется, открывается общий рейтинг.
