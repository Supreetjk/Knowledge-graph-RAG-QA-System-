import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import query, ingest, graph
from backend.services.graph_service import get_graph_service
from backend.services.vector_service import get_vector_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

app = FastAPI(
    title="Knowledge Graph RAG QA API",
    description="Hybrid Knowledge Graph + Vector RAG Question-Answering system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(query.router,  prefix="/api", tags=["Query"])
app.include_router(ingest.router, prefix="/api", tags=["Ingest"])
app.include_router(graph.router,  prefix="/api", tags=["Graph"])


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["Health"])
async def health():
    graph_svc  = get_graph_service()
    vector_svc = get_vector_service()
    return {
        "status": "healthy",
        "neo4j":   {"connected": graph_svc.is_connected,  **graph_svc.get_stats()},
        "chromadb": {"connected": True,                  **vector_svc.get_stats()},
    }


# ── Lifecycle ─────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    logging.info("🚀 Starting Knowledge Graph RAG QA API …")
    get_graph_service()
    get_vector_service()


@app.on_event("shutdown")
async def on_shutdown():
    get_graph_service().close()
    logging.info("👋 API shutting down.")
