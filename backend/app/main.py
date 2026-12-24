from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    admin,
    auth,
    complaints,
    dashboard,
    evidence,
    graph,
    investigations,
    patrol,
    reports,
    risk,
    websites,
)
from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware
from app.db.seed import seed_database
from app.db.session import Base, SessionLocal, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Initialize schema & idempotent demo dataset
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="NETRATRACE API",
    description=(
        "Agentic AI-Powered Cybercrime Intelligence, Fraud Website Detection, "
        "and Automated Cyber Patrolling Platform — Tamil Nadu Police Hackathon 2026"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(RateLimitMiddleware, max_requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)
_cors_origins = settings.cors_origin_list
_allow_all = _cors_origins == ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if _allow_all else _cors_origins,
    allow_origin_regex=".*" if _allow_all else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(complaints.router)
app.include_router(investigations.router)
app.include_router(websites.router)
app.include_router(patrol.router)
app.include_router(graph.router)
app.include_router(risk.router)
app.include_router(evidence.router)
app.include_router(reports.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "NETRATRACE",
        "hackathon": "Tamil Nadu Police Hackathon 2026",
        "database": "sqlite" if settings.is_sqlite else "postgresql",
    }


# Serve built React frontend directly from FastAPI so http://127.0.0.1:8000
# runs both the frontend and backend together on a single origin.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend_spa(full_path: str):
    if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
        raise HTTPException(status_code=404, detail="Not Found")
    if not FRONTEND_DIST.exists():
        return {
            "service": "NETRATRACE API",
            "status": "running",
            "docs": "/docs",
            "frontend": "Run 'npm --prefix frontend run dev' or build frontend/dist",
        }
    dist_root = FRONTEND_DIST.resolve()
    candidate = (dist_root / full_path).resolve()
    if full_path and candidate.is_file() and str(candidate).startswith(str(dist_root)):
        return FileResponse(candidate)
    index_file = dist_root / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Frontend build not found")
