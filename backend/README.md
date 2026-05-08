# FocusAI Backend

FastAPI backend for activity ingestion, focus sessions, scoring, analytics, and local Ollama classification.

## Run (dev)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m backend
```

## Notes

- Uses SQLite by default (`focusai.db` in `backend/`)
- Uses Chroma persistent store (`backend/.chroma/`)
- Exposes SSE at `/realtime/events` for the dashboard

