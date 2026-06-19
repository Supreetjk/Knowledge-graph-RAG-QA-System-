import logging
from typing import Dict, Any, List

from backend.services.graph_service import get_graph_service
from backend.services.vector_service import get_vector_service
from backend.services.llm_service import (
    extract_query_entities,
    extract_entities_and_relations,
    generate_answer,
)

logger = logging.getLogger(__name__)


# ── Text chunking ─────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 60) -> List[str]:
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


# ── Ingest pipeline ───────────────────────────────────────────────────────────

async def ingest_document(text: str, source_name: str = "document") -> Dict[str, Any]:
    graph_svc = get_graph_service()
    vector_svc = get_vector_service()

    chunks = chunk_text(text)
    total_chunks = 0
    total_entities = 0

    for i, chunk in enumerate(chunks):
        # ── Vector store
        meta = [{"source": source_name, "chunk_index": i}]
        added = vector_svc.add_documents([chunk], meta)
        total_chunks += added

        # ── Knowledge graph (every other chunk to save API quota)
        if i % 2 == 0 and graph_svc.is_connected:
            try:
                extracted = extract_entities_and_relations(chunk)
                result = graph_svc.add_entities_and_relationships(
                    extracted.get("entities", []),
                    extracted.get("relationships", []),
                    source_name,
                )
                total_entities += result["entities"]
            except Exception as e:
                logger.error(f"Entity extraction failed (chunk {i}): {e}")

    return {
        "chunks_processed": total_chunks,
        "entities_extracted": total_entities,
        "source": source_name,
    }


# ── Query pipeline ────────────────────────────────────────────────────────────

async def answer_question(
    question: str,
    use_graph: bool = True,
    use_vector: bool = True,
) -> Dict[str, Any]:
    graph_svc = get_graph_service()
    vector_svc = get_vector_service()

    graph_context, vector_context, sources = "", "", []

    # ── Graph retrieval
    if use_graph and graph_svc.is_connected:
        try:
            entities = extract_query_entities(question)
            logger.info(f"Query entities: {entities}")
            if entities:
                graph_context = graph_svc.query_graph(entities)
                if graph_context:
                    sources.append(f"Knowledge Graph ({len(entities)} entities found)")
        except Exception as e:
            logger.error(f"Graph retrieval error: {e}")

    # ── Vector retrieval
    if use_vector:
        try:
            hits = vector_svc.search(question, n_results=5)
            if hits:
                vector_context = "\n\n---\n\n".join(h["text"] for h in hits)
                sources += list({h["metadata"].get("source", "document") for h in hits})
        except Exception as e:
            logger.error(f"Vector retrieval error: {e}")

    answer = generate_answer(question, graph_context, vector_context)

    snippet = vector_context[:500] + "..." if len(vector_context) > 500 else vector_context

    return {
        "answer": answer,
        "sources": list(set(sources)),
        "graph_context": graph_context,
        "vector_context": snippet,
    }
