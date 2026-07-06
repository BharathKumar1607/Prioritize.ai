"""
Prioritize.ai -- FastAPI Application Entry Point

A civic tech platform helping Members of Parliament consolidate
and rank citizen development requests using Gemini AI.

Run with:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

import sys
import io
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.routers import intake, dashboard

# Fix Windows console encoding for unicode
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# Resolve frontend directory
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


# -- Lifespan: startup / shutdown events + auto-seed --------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize services on startup, seed data."""
    print("=" * 60)
    print("  [*] Prioritize.ai -- Starting up")
    print("=" * 60)

    if settings.is_mock_mode:
        print("  [MOCK MODE] No real API calls")
        print("     -> Gemini: returning mock extractions")
        print("     -> Firestore: using in-memory storage")

        # Auto-seed test data in mock mode
        from backend.seed_data import SEED_DATA
        from backend.services import firestore_service
        print("  [SEED] Loading test data...")
        for extraction in SEED_DATA:
            await firestore_service.create_request(
                extraction=extraction,
                input_type="text",
                raw_text=f"[SEED] {extraction.summary}",
            )
        print(f"  [SEED] Loaded {len(SEED_DATA)} test requests")
    else:
        print("  [PRODUCTION MODE]")
        print(f"     -> Gemini: using real API key ({settings.gemini_api_key[:8]}...)")
        print(f"     -> Firestore: project '{settings.firebase_project_id}'")

    print("=" * 60)
    print("  Dashboard: http://localhost:8000")
    print("  API Docs:  http://localhost:8000/docs")
    print("=" * 60)

    yield

    print("\n[*] Prioritize.ai -- Shutting down")


# -- FastAPI App ---------------------------------------------------------------

app = FastAPI(
    title="Prioritize.ai",
    description=(
        "A civic tech platform that helps Members of Parliament "
        "consolidate and rank citizen development requests. "
        "Uses Gemini AI to extract structured data from text and audio inputs."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# -- CORS ----------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -- Include API Routers -------------------------------------------------------

app.include_router(intake.router)
app.include_router(dashboard.router)


# -- Serve Frontend Static Files -----------------------------------------------

# Mount CSS and JS as static directories
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# Serve index.html at the root
@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the frontend dashboard."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


# -- Dynamic Port Binding for Render & Local Execution -------------------------

if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    print(f"[*] Launching uvicorn on 0.0.0.0:{port}")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=False)

