from fastapi import APIRouter, HTTPException

from backend.models import QueryRequest, QueryResponse
from backend.services.rag_pipeline import answer_question
from tenacity import RetryError

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Answer a question using the hybrid Knowledge Graph + Vector RAG pipeline."""
    try:
        result = await answer_question(
            question=request.question,
            use_graph=request.use_graph,
            use_vector=request.use_vector,
        )
        return QueryResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RetryError:
        raise HTTPException(
            status_code=429, 
            detail="Gemini API Quota Exceeded. Our free tier is extremely strict today — please wait 60 seconds and try again, or add your own premium API key."
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
