from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    backend: str = os.environ.get("BACKEND", "groq")

    # Groq
    groq_api_key: str = os.environ.get("GROQ_API_KEY", "")
    groq_llm_model: str = os.environ.get("GROQ_LLM_MODEL", "llama-3.3-70b-versatile")

    # OpenAI (fallback)
    openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
    openai_llm_model: str = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    openai_embed_model: str = os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small")

    # Embeddings — always free local model
    embed_model: str = os.environ.get("EMBED_MODEL", "all-MiniLM-L6-v2")

    # Ollama
    ollama_base_url: str = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_llm_model: str = os.environ.get("OLLAMA_LLM_MODEL", "llama3.2")
    ollama_embed_model: str = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    # Tavily (optional)
    tavily_api_key: str = os.environ.get("TAVILY_API_KEY", "")

    # RAG
    chunk_size: int = int(os.environ.get("CHUNK_SIZE", 800))
    chunk_overlap: int = int(os.environ.get("CHUNK_OVERLAP", 150))
    top_k: int = int(os.environ.get("TOP_K_RETRIEVAL", 5))
    confidence_threshold: float = float(os.environ.get("CONFIDENCE_THRESHOLD", 0.35))

    # Paths
    chroma_persist_dir: Path = BASE_DIR / os.environ.get("CHROMA_PERSIST_DIR", "data/chroma_db")
    sql_db_path: Path = BASE_DIR / os.environ.get("SQL_DB_PATH", "database/trials.db")
    pdf_dir: Path = BASE_DIR / os.environ.get("PDF_DIR", "data/sample_pdfs")

    @property
    def llm_model(self):
        if self.backend == "groq":
            return self.groq_llm_model
        elif self.backend == "ollama":
            return self.ollama_llm_model
        return self.openai_llm_model

settings = Settings()