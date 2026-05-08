from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from backend.config import settings
from backend.db import SessionLocal, engine
from backend.models import Base, FocusMode
from backend.utils import list_to_csv

from backend.api.activity import router as activity_router
from backend.api.analytics import router as analytics_router
from backend.api.classify import router as ai_router
from backend.api.modes import router as modes_router
from backend.api.realtime import router as realtime_router
from backend.api.sessions import router as sessions_router


log = logging.getLogger("focusai")


def _seed_modes() -> None:
    defaults = [
        {
            "name": "Coding",
            "description": "Software development, debugging, building projects.",
            "allowed_apps": ["code", "cursor", "terminal", "kitty", "alacritty"],
            "allowed_websites": ["github.com", "stackoverflow.com", "docs.python.org", "developer.mozilla.org"],
            "productive_keywords": ["error", "stack trace", "pull request", "issue", "docs", "api", "fastapi", "sql"],
            "distraction_keywords": ["meme", "music", "reaction", "prank", "celebrity", "gaming", "fortnite"],
        },
        {
            "name": "Security Research",
            "description": "CTFs, pentesting labs, vuln research, reading advisories.",
            "allowed_apps": ["burpsuite", "wireshark", "terminal", "firefox", "chrome"],
            "allowed_websites": ["owasp.org", "portswigger.net", "cve.mitre.org", "nvd.nist.gov", "github.com"],
            "productive_keywords": ["xss", "sqli", "rce", "cve", "exploit", "burp", "payload", "mitre"],
            "distraction_keywords": ["trailer", "music video", "funny", "compilation", "gameplay"],
        },
        {
            "name": "Study",
            "description": "Focused study with minimal distractions.",
            "allowed_apps": ["okular", "zathura", "libreoffice", "obsidian", "notion", "terminal"],
            "allowed_websites": ["wikipedia.org", "khanacademy.org", "coursera.org", "edx.org"],
            "productive_keywords": ["lecture", "notes", "chapter", "exercise", "quiz", "syllabus"],
            "distraction_keywords": ["shorts", "tiktok", "instagram", "reels", "meme"],
        },
        {
            "name": "Learning",
            "description": "Tutorials and skill-building with allowance for docs/video lessons.",
            "allowed_apps": ["firefox", "chrome", "terminal", "code", "cursor"],
            "allowed_websites": ["youtube.com", "developer.mozilla.org", "docs.python.org", "udemy.com"],
            "productive_keywords": ["tutorial", "course", "lesson", "walkthrough", "documentation"],
            "distraction_keywords": ["vlog", "prank", "reaction", "drama"],
        },
        {
            "name": "Deep Work",
            "description": "No multitasking; minimize context switching and entertainment.",
            "allowed_apps": ["code", "cursor", "terminal", "obsidian"],
            "allowed_websites": ["github.com", "docs.python.org", "developer.mozilla.org"],
            "productive_keywords": ["spec", "design", "refactor", "benchmark", "test"],
            "distraction_keywords": ["youtube", "reddit", "twitter", "x.com", "tiktok", "instagram"],
        },
    ]

    with SessionLocal() as db:
        for d in defaults:
            res = db.execute(select(FocusMode).where(FocusMode.name == d["name"]))
            if res.scalar_one_or_none():
                continue
            db.add(
                FocusMode(
                    name=d["name"],
                    description=d["description"],
                    allowed_apps_csv=list_to_csv(d["allowed_apps"]),
                    allowed_websites_csv=list_to_csv(d["allowed_websites"]),
                    productive_keywords_csv=list_to_csv(d["productive_keywords"]),
                    distraction_keywords_csv=list_to_csv(d["distraction_keywords"]),
                )
            )
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    Base.metadata.create_all(bind=engine)
    _seed_modes()
    yield


app = FastAPI(
    title="FocusAI Backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(modes_router)
app.include_router(sessions_router)
app.include_router(activity_router)
app.include_router(analytics_router)
app.include_router(ai_router)
app.include_router(realtime_router)


@app.get("/health")
def health():
    return {"ok": True}


def main() -> None:
    uvicorn.run(
        "backend.app:app",
        host=settings.focusai_host,
        port=settings.focusai_port,
        reload=settings.focusai_env == "dev",
        log_level="info",
    )


if __name__ == "__main__":
    main()

