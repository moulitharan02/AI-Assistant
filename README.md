# FocusAI – Local AI-Powered Productivity & Focus Assistant (Offline-First)

FocusAI is a privacy-first, **fully local** productivity and focus assistant. It monitors desktop + browser activity on-device, classifies context using **local Ollama models**, computes focus scores, and provides a modern dashboard with analytics.

This repository is a monorepo:

```
focus-ai/
├── backend/            # FastAPI + SQLite + SQLAlchemy + Chroma memory + Ollama integration
├── tracker/            # Linux-first activity tracker daemon (optional Windows support)
├── browser_extension/  # Manifest V3 Chrome-compatible extension
├── frontend/           # React + Vite + Tailwind dashboard
├── ai_models/          # Prompt templates + model notes
├── notifications/      # Notification helpers (Linux notify-send, etc.)
├── docs/               # API docs, architecture, setup guides
├── tests/              # Backend unit tests
├── scripts/            # Dev + build scripts
├── docker/             # Docker + compose
└── README.md
```

## Quickstart (Linux)

### 1) Install Ollama (local LLM runtime)

- Install Ollama following official instructions, then pull a model:

```bash
ollama pull llama3
# or
ollama pull mistral
```

Ensure Ollama is running:

```bash
ollama serve
```

### 2) Backend (FastAPI)

```bash
cd focus-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m backend.app
```

Backend will run at `http://127.0.0.1:8000` and Swagger UI at `http://127.0.0.1:8000/docs`.

### 3) Desktop tracker daemon

In a new terminal:

```bash
cd focus-ai/tracker
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m tracker.main
```

### 4) Browser extension

1. Open Chrome/Brave -> Extensions -> Enable Developer mode
2. Click “Load unpacked”
3. Select `focus-ai/browser_extension`

The extension will stream active tab events to the backend.

### 5) Frontend dashboard

```bash
cd focus-ai/frontend
npm install
npm run dev
```

Open the UI at the printed local URL.

## Docker

```bash
cd focus-ai
docker compose -f docker/docker-compose.yml up --build
```

## Privacy

- **No cloud calls**
- **No telemetry**
- All data stored locally in SQLite + local vector DB (Chroma)
- Local-only AI via Ollama

## Documentation

See `docs/`:
- `docs/ARCHITECTURE.md`
- `docs/API.md`
- `docs/SECURITY.md`
- `docs/OLLAMA.md`

