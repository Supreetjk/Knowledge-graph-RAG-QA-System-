from fastapi import APIRouter, HTTPException

from backend.models import GraphResponse
from backend.services.graph_service import get_graph_service

router = APIRouter()


@router.get("/graph", response_model=GraphResponse)
async def get_graph(limit: int = 150):
    """Return all graph nodes and edges for visualization."""
    try:
        data = get_graph_service().get_all_graph_data(limit=limit)
        return GraphResponse(**data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graph/stats")
async def get_graph_stats():
    """Return node / relationship counts and connection status."""
    try:
        svc = get_graph_service()
        stats = svc.get_stats()
        return {"connected": svc.is_connected, **stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
