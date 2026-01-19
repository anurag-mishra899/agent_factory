"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .database import init_db, close_db
from .api import tools, agents, threads, stream, audit

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    os.makedirs("data", exist_ok=True)
    os.makedirs(settings.memory_root_path, exist_ok=True)
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="Agent Factory",
    description="Multi-agent orchestration system with LangGraph",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    if settings.debug:
        raise exc
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": type(exc).__name__},
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


# Include routers
app.include_router(tools.router, prefix="/api", tags=["tools"])
app.include_router(agents.router, prefix="/api", tags=["agents"])
app.include_router(threads.router, prefix="/api", tags=["threads"])
app.include_router(stream.router, prefix="/api", tags=["stream"])
app.include_router(audit.router, prefix="/api", tags=["audit"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
