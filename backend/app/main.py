"""
CircuLytix v2 — FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.services.ml_service import ml_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown events."""
    # Startup
    await connect_to_mongo()
    ml_service.load_model()
    print(f"[START] {settings.APP_NAME} v{settings.APP_VERSION} started on port {settings.PORT}")
    yield
    # Shutdown
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Advanced AI-driven Life Cycle Assessment & Material Flow Analysis platform "
        "for the metallurgy sector. Features XGBoost+SHAP explainability, Monte Carlo "
        "uncertainty, NetworkX material flows, and TOPSIS decision analysis."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register Routers ---
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.routes.predict import router as predict_router
from app.routes.history import router as history_router
from app.routes.simulate import router as simulate_router
from app.routes.mfa import router as mfa_router
from app.routes.scenarios import router as scenarios_router

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(predict_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(simulate_router, prefix="/api/v1")
app.include_router(mfa_router, prefix="/api/v1")
app.include_router(scenarios_router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
        "endpoints": {
            "auth": "/api/v1/auth",
            "predict": "/api/v1/predict",
            "simulate": "/api/v1/simulate",
            "mfa": "/api/v1/mfa/graph",
            "scenarios": "/api/v1/scenarios/compare",
            "history": "/api/v1/history",
        },
    }
