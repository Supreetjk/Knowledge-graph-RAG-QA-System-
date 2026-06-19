from pydantic import BaseModel
from typing import List, Optional


# ── Query ────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    use_graph: bool = True
    use_vector: bool = True


class QueryResponse(BaseModel):
    answer: str
    sources: List[str] = []
    graph_context: Optional[str] = None
    vector_context: Optional[str] = None


# ── Ingest ───────────────────────────────────────────────────────────────────

class IngestResponse(BaseModel):
    status: str
    chunks_processed: int
    entities_extracted: int
    message: str


# ── Graph ────────────────────────────────────────────────────────────────────

class GraphNode(BaseModel):
    id: str
    label: str
    type: str


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    total_nodes: int
    total_edges: int
