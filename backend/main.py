"""
CoalIntel AI -- FastAPI application entrypoint.

Run with:
    python -m uvicorn backend.main:app --reload

Then open http://127.0.0.1:8000/ for the app, or http://127.0.0.1:8000/docs
for the interactive API docs.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.database import init_db
from backend.routers import router

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(
    title="AI-Powered Geological, Mining and Reporting Solution",
    description="CoalIntel AI -- CMPDI/CIL document intelligence backend",
    version="0.1.0",
)

# Permissive CORS for the hackathon demo -- the frontend is served from the
# same origin anyway, but this keeps things working if it's opened separately
# (e.g. a live-server preview) during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


app.include_router(router)

# Serve the frontend last, as a catch-all, so /api/* routes above always take
# precedence over static file matching.
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
