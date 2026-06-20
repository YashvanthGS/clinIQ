"""
cliniq/app/ingestion.py
Ingest clinical trial PDFs → chunk → embed → store in ChromaDB.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import settings


def _file_hash(path: Path) -> str:
    """Return MD5 of file bytes (used as stable doc-source id)."""
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]


def load_pdfs(pdf_dir: Path | None = None) -> List[Document]:
    """Load all PDFs from *pdf_dir* and return raw LangChain Documents."""
    pdf_dir = pdf_dir or settings.pdf_dir
    docs: List[Document] = []

    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in '{pdf_dir}'. "
            "Add clinical trial PDFs there before running ingestion."
        )

    for pdf_path in pdf_files:
        print(f"  Loading: {pdf_path.name}")
        loader = PyPDFLoader(str(pdf_path))
        pages = loader.load()
        # Tag every page with the originating filename
        for page in pages:
            page.metadata["source_file"] = pdf_path.name
            page.metadata["file_hash"] = _file_hash(pdf_path)
        docs.extend(pages)

    print(f"  Loaded {len(docs)} pages from {len(pdf_files)} PDF(s).")
    return docs


def split_documents(docs: List[Document]) -> List[Document]:
    """Chunk documents using a RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""],
        length_function=len,
    )
    chunks = splitter.split_documents(docs)
    print(f"  Created {len(chunks)} chunks "
          f"(size={settings.chunk_size}, overlap={settings.chunk_overlap}).")
    return chunks


def build_vector_store(
    chunks: List[Document],
    persist_dir: Path | None = None,
    reset: bool = False,
) -> Chroma:
    """Embed chunks and persist to ChromaDB. Returns the Chroma instance."""
    persist_dir = persist_dir or settings.chroma_persist_dir
    persist_dir.mkdir(parents=True, exist_ok=True)

    embeddings = OpenAIEmbeddings(
        model=settings.embed_model,
        openai_api_key=settings.openai_api_key,
    )

    if reset and persist_dir.exists():
        import shutil
        shutil.rmtree(persist_dir)
        persist_dir.mkdir(parents=True)
        print("  Cleared existing vector store.") 

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(persist_dir),
        collection_name="cliniq_docs",
    )
    print(f"  Stored {len(chunks)} vectors in '{persist_dir}'.")
    return vector_store


def load_vector_store(persist_dir: Path | None = None) -> Chroma:
    """Load an existing ChromaDB vector store from disk."""
    persist_dir = persist_dir or settings.chroma_persist_dir
    from langchain_huggingface import HuggingFaceEmbeddings
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embed_model,
        model_kwargs={"device": "cpu"},
    )
    return Chroma(
        persist_directory=str(persist_dir),
        embedding_function=embeddings,
        collection_name="cliniq_docs",
    )


def ingest_pipeline(reset: bool = False) -> Chroma:
    """Full ingestion pipeline: load → split → embed → store."""
    print("\n[1/3] Loading PDFs …")
    docs = load_pdfs()

    print("[2/3] Splitting into chunks …")
    chunks = split_documents(docs)

    print("[3/3] Building vector store …")
    vs = build_vector_store(chunks, reset=reset)

    print("✓ Ingestion complete.\n")
    return vs
