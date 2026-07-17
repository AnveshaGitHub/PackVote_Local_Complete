# PackVote - AI Powered Travel Planning App 

This is a modified version of PackVote that runs with **zero setup**:
- No MySQL server needed — swapped for a local SQLite file, created automatically.
- No login/register step — a demo user is auto-provisioned and auto-loaded in the browser.

## 1. Clone / unzip and enter the backend folder

```bash
cd PackVote_Complete/backend
```

## 2. Install dependencies

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Run

```bash
python app.py
```

Flask starts on `http://localhost:5000` and serves the frontend too — open that URL in a browser and you're straight into the app, no login screen.

That's it. On first run you'll see in the terminal:

```
✅ DB tables ready (SQLite: .../backend/packvote.db)
✅ Demo user ready (no sign-in required)
🌍 PackVote starting...
📍 http://127.0.0.1:5000
```

## What changed from the original repo

| | Original | This version |
|---|---|---|
| Database | MySQL (cloud, required) | SQLite (`backend/packvote.db`, auto-created) |
| Sign-in | Register/login required | Auto-injected demo user (`demo0001`) |
| Setup steps | MySQL creds, `.env` | None — just `pip install` + `python app.py` |

Details:
- **`backend/database.py`** — replaced the `pymysql`/MySQL layer with `sqlite3`, keeping the same function names (`get_connection`, `execute_query`, `execute_one`, `init_db`) so no other backend file had to change. Added `ensure_demo_user()`, called once at startup, which creates a fixed user (`demo0001` / Demo User) if it doesn't exist yet.
- **`backend/auth.py`** / **`backend/app.py`** — the 3 spots using MySQL's `ON DUPLICATE KEY UPDATE` were rewritten as SQLite's `ON CONFLICT(...) DO UPDATE SET ...` (needed for re-voting and updating travel preferences).
- **`backend/requirements.txt`** — dropped `pymysql` (SQLite is built into Python).
- **`frontend/app.js`** — `API` now points to `http://localhost:5000/api`, and a small snippet auto-fills `localStorage['PackVote_user']` with the demo user on page load, so the auth guards in `dashboard.html`, `vote.html`, and `results.html` never redirect to `login.html`.

Optional: set `GROQ_API_KEY` / `GROQ_URL` env vars for AI-generated itineraries, and `GMAIL_USER` / `GMAIL_PASSWORD` for email notifications — both are optional and the app works without them.

## Resetting data

The whole app state lives in `backend/packvote.db`. Delete it to start fresh:

```bash
rm backend/packvote.db
python app.py
```
