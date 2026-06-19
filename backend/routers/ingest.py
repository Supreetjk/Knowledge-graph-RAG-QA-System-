import io
import logging

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from backend.models import IngestResponse
from backend.services.rag_pipeline import ingest_document

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Parsers ───────────────────────────────────────────────────────────────────

def _parse_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _parse_docx(data: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs)


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/ingest", response_model=IngestResponse)
async def ingest(
    file: UploadFile = File(None),
    text: str = Form(None),
):
    """Ingest a document (PDF / DOCX / TXT) or raw text into the RAG system."""
    content = ""
    source_name = "manual_input"

    try:
        if file:
            raw = await file.read()
            source_name = file.filename

            if file.filename.lower().endswith(".pdf"):
                content = _parse_pdf(raw)
            elif file.filename.lower().endswith(".docx"):
                content = _parse_docx(raw)
            elif file.filename.lower().endswith(".txt"):
                content = raw.decode("utf-8", errors="ignore")
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported file type. Please upload PDF, DOCX, or TXT.",
                )
        elif text:
            content = text
        else:
            raise HTTPException(status_code=400, detail="Provide a file or text.")

        if not content.strip():
            raise HTTPException(status_code=400, detail="Document appears to be empty.")

        result = await ingest_document(content, source_name)

        return IngestResponse(
            status="success",
            chunks_processed=result["chunks_processed"],
            entities_extracted=result["entities_extracted"],
            message=f"✅ '{source_name}' ingested successfully.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ingest error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
