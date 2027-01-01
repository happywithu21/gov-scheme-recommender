"""
main.py
-------
Production-ready entry point for the YojanaMitra FastAPI application.
- CORS origins loaded from environment variables
- Structured logging for Render log streaming
- Health check endpoint for Render's uptime monitoring
"""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from app.database import Base, engine, SessionLocal, db_init_error
from app.models import scheme as _scheme_model  # noqa: F401 - register ORM models
from app.api.routes import router as api_router

# Load .env for local development (no-op in production where env vars are set directly)
load_dotenv()

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("yojanamitra")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure database tables exist on startup without crashing health checks."""
    if Base is not None and engine is not None:
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables verified/created successfully.")
        except Exception as e:
            logger.error(f"Database initialization failed on startup: {e}")
    else:
        logger.warning("Database engine is not configured; skipping table creation.")
    yield


# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="YojanaMitra API",
    description="YojanaMitra – Your companion for government schemes. Discover and recommend government schemes based on citizen eligibility.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────────────────────────────
# Read from env so the same code works locally and on Render without changes.
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    FRONTEND_URL,                          # Vercel production URL
    "https://yojanamitra-seven.vercel.app",  # explicit fallback
]
# Deduplicate
origins = list(set(origins))

logger.info(f"CORS allowed origins: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ─────────────────────────────────────────────────────────────────────
app.include_router(api_router, prefix="/api/v1")

# ── Health / Root endpoints ────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Root health check – used by Render to confirm the service is alive."""
    return {
        "status": "ok",
        "service": "YojanaMitra API",
        "version": "1.0.0",
        "docs": "/docs",
    }

@app.get("/health", tags=["Health"])
async def health():
    """Lightweight health-check endpoint for Render uptime monitoring."""
    return {
        "status": "healthy",
        "db_configured": SessionLocal is not None,
        "db_error": db_init_error,
    }
