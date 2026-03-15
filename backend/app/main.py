import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.mcp.server import router as mcp_router
from app.config import get_settings
from app.db.vector_store import get_vector_store
from app.tools.sql_tool import _init_sample_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Agentic Research Analyst...")
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
    get_vector_store()      # init ChromaDB
    _init_sample_data()     # init SQLite sample data
    logger.info("✅ All systems ready")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Agentic Research Analyst",
    description="Claude-powered multi-tool agentic research system with MCP",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(mcp_router)


@app.get("/")
async def root():
    return {
        "app": "Agentic Research Analyst",
        "version": "1.0.0",
        "docs": "/docs",
        "mcp_server": "/mcp",
        "api": "/api"
    }
