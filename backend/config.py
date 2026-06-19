from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Google Gemini ────────────────────────────────────────────
    GOOGLE_API_KEY: str = ""

    # ── Neo4j ────────────────────────────────────────────────────
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password123"

    # ── ChromaDB ─────────────────────────────────────────────────
    CHROMA_PERSIST_DIR: str = "./data/chroma_db"
    CHROMA_COLLECTION: str = "knowledge_base"

    # ── App ──────────────────────────────────────────────────────
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
