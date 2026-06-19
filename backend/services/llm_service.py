import json
import re
import logging
from typing import List, Dict, Any

import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

from backend.config import settings

logger = logging.getLogger(__name__)

# ── Configure Gemini ─────────────────────────────────────────────────────────
_configured = False


def _ensure_configured():
    global _configured
    if not _configured:
        if not settings.GOOGLE_API_KEY or settings.GOOGLE_API_KEY == "your_google_api_key_here":
            raise ValueError(
                "GOOGLE_API_KEY is not set. Please add it to your .env file."
            )
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        _configured = True


EMBEDDING_MODEL = "models/text-embedding-004"
LLM_MODEL = "gemini-2.0-flash"


# ── Embeddings ───────────────────────────────────────────────────────────────

@retry(
    retry=retry_if_exception_type(ResourceExhausted),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    before_sleep=lambda retry_state: logger.warning(f"Rate limited during embedding. Retrying in {retry_state.next_action.sleep}s...")
)
def get_embedding(text: str) -> List[float]:
    """Generate a 768-dim embedding via Gemini text-embedding-004."""
    _ensure_configured()
    result = genai.embed_content(model=EMBEDDING_MODEL, content=text)
    return result["embedding"]


# ── Entity / Relation Extraction ─────────────────────────────────────────────

@retry(
    retry=retry_if_exception_type(ResourceExhausted),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    before_sleep=lambda retry_state: logger.warning(f"Rate limited during extraction. Retrying in {retry_state.next_action.sleep}s...")
)
def extract_entities_and_relations(text: str) -> Dict[str, Any]:
    """Use Gemini to extract entities and relationships from a text chunk."""
    _ensure_configured()
    model = genai.GenerativeModel(LLM_MODEL)

    prompt = f"""Extract all named entities and relationships from the text below.

Return ONLY a valid JSON object — no markdown, no explanation — with this exact structure:
{{
  "entities": [
    {{"name": "...", "type": "PERSON|ORGANIZATION|LOCATION|CONCEPT|EVENT|PRODUCT|OTHER", "description": "..."}}
  ],
  "relationships": [
    {{"source": "entity_name", "target": "entity_name", "type": "RELATED_TO|WORKS_FOR|LOCATED_IN|PART_OF|CAUSES|AFFECTS|USES|CREATES|OTHER", "description": "..."}}
  ]
}}

Text:
{text}"""

    try:
        response = model.generate_content(prompt)
        raw = response.text.strip()
        # Strip markdown fences if present
        raw = re.sub(r"```json?\n?", "", raw)
        raw = re.sub(r"\n?```", "", raw)
        return json.loads(raw)
    except ResourceExhausted:
        raise # Let tenacity handle it
    except Exception as e:
        logger.warning(f"Entity extraction failed: {e}")
        return {"entities": [], "relationships": []}


@retry(
    retry=retry_if_exception_type(ResourceExhausted),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    before_sleep=lambda retry_state: logger.warning(f"Rate limited during entity query. Retrying in {retry_state.next_action.sleep}s...")
)
def extract_query_entities(question: str) -> List[str]:
    """Extract key entity names from a user question for graph lookup."""
    _ensure_configured()
    model = genai.GenerativeModel(LLM_MODEL)

    prompt = f"""Extract the key named entities and concepts from this question that are useful for searching a knowledge graph.

Question: {question}

Return ONLY a JSON array of strings (entity names). Example: ["Einstein", "Theory of Relativity"]
No markdown, no explanation."""

    try:
        response = model.generate_content(prompt)
        raw = response.text.strip()
        raw = re.sub(r"```json?\n?", "", raw)
        raw = re.sub(r"\n?```", "", raw)
        return json.loads(raw)
    except ResourceExhausted:
        raise # Let tenacity handle it
    except Exception as e:
        logger.warning(f"Query entity extraction failed: {e}")
        return []


# ── Answer Generation ─────────────────────────────────────────────────────────

@retry(
    retry=retry_if_exception_type(ResourceExhausted),
    wait=wait_exponential(multiplier=1.5, min=4, max=60),
    stop=stop_after_attempt(5),
    before_sleep=lambda retry_state: logger.warning(f"Rate limited during answer generation. Retrying in {retry_state.next_action.sleep}s...")
)
def generate_answer(
    question: str,
    graph_context: str = "",
    vector_context: str = "",
) -> str:
    """Generate a grounded answer using Gemini with combined context."""
    _ensure_configured()
    model = genai.GenerativeModel(LLM_MODEL)

    parts = []
    if graph_context:
        parts.append(f"=== Knowledge Graph Context ===\n{graph_context}")
    if vector_context:
        parts.append(f"=== Document Context ===\n{vector_context}")

    context = "\n\n".join(parts) if parts else "No context available."

    prompt = f"""You are an expert AI assistant backed by a Knowledge Graph RAG system.
Use the provided context to answer the question accurately and comprehensively.
If context is insufficient, say so and answer from general knowledge.

CONTEXT:
{context}

QUESTION: {question}

INSTRUCTIONS:
- Provide a clear, well-structured answer.
- Reference specific entities or relationships from the graph context when helpful.
- Be concise but thorough.

ANSWER:"""

    response = model.generate_content(prompt)
    return response.text
