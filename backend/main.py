from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from typing import List
import json
import time
import logging

from core.config import settings
from api.routes import transaction_router, analytics_router, ml_router, dashboard_router
from db.database import init_db
from services.websocket_manager import WebSocketManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

# WebSocket manager for real-time updates
websocket_manager = WebSocketManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    logger.info(f"Nexus-Shield v{settings.APP_VERSION} started on {settings.HOST}:{settings.PORT}")
    yield
    # Shutdown
    logger.info("Nexus-Shield stopped")

app = FastAPI(
    title="Nexus-Shield API",
    description="Bi-Directional LSTM & Graph-Based Hub for Mule Detection",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# -------------------------------------------------------------------
# Middleware
# -------------------------------------------------------------------
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    if elapsed > 2.0:
        logger.warning(f"Slow request: {request.method} {request.url.path} took {elapsed:.2f}s")
    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "path": str(request.url.path)}
    )


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------
app.include_router(transaction_router.router, prefix="/api/v1/transactions", tags=["Transactions"])
app.include_router(analytics_router.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(ml_router.router, prefix="/api/v1/ml", tags=["Machine Learning"])
app.include_router(dashboard_router.router, prefix="/api/v1/dashboard", tags=["Dashboard"])


# -------------------------------------------------------------------
# WebSocket
# -------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await websocket_manager.handle_client_message(websocket, data)
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)


# -------------------------------------------------------------------
# Health / info endpoints
# -------------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "message": "Nexus-Shield: Mule Detection System",
        "version": settings.APP_VERSION,
        "status": "operational",
        "features": {
            "real_time_detection": settings.ENABLE_REAL_TIME_DETECTION,
            "graph_analytics": settings.ENABLE_GRAPH_ANALYTICS,
            "lstm_prediction": settings.ENABLE_LSTM_PREDICTION,
            "community_detection": settings.ENABLE_COMMUNITY_DETECTION,
            "temporal_analysis": settings.ENABLE_TEMPORAL_ANALYSIS,
        }
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "nexus-shield-backend",
        "version": settings.APP_VERSION,
        "websocket_connections": len(websocket_manager.active_connections)
    }


@app.get("/api/v1/ws/stats")
async def websocket_stats():
    return websocket_manager.get_connection_stats()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )