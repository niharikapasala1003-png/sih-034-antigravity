"""
FastAPI Application Entrypoint for SIH 26034.
Legal Metrology Compliance Verification System for Packaged Commodities.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import health_router, history_router, verification_router
from .config import settings
from .db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown tasks."""
    init_db()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Automated compliance verification system for packaged commodity labels "
        "under the Legal Metrology (Packaged Commodities) Rules, 2011.\n\n"
        "Features:\n"
        "- Image preprocessing & contrast enhancement (OpenCV)\n"
        "- Optical Character Recognition & text extraction (EasyOCR)\n"
        "- Deterministic field extraction for mandatory declarations\n"
        "- Configurable, explainable Rule Engine verification\n"
        "- Audit trail & PostgreSQL/SQLite persistence\n"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Configure CORS for Flutter mobile client and web dashboards
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount direct routes required by spec:
# GET /health, POST /verify-label, GET /verification/{id}, GET /verifications
app.include_router(health_router)
app.include_router(verification_router)
app.include_router(history_router)

# Also mount under API prefix /api/v1 for versioned clients
app.include_router(health_router, prefix=settings.API_PREFIX)
app.include_router(verification_router, prefix=settings.API_PREFIX)
app.include_router(history_router, prefix=settings.API_PREFIX)

# Static file serving for uploaded preview images
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
