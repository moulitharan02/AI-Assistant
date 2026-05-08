# FocusAI Tracker

Linux-first desktop activity tracker. Collects:

- active window title
- app name (WM_CLASS where available)
- idle time (keyboard/mouse inactivity)
- rough context switching rate (events in last 5 minutes)

It posts data to the backend at `/activity/ingest`.

## Run

```bash
cd tracker
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m tracker
```

## Dependencies (Linux)

For best results on X11:

- `xdotool`
- `xprop`

Wayland may restrict active-window inspection; you will still get basic titles depending on compositor policy.

