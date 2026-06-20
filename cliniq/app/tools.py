"""
cliniq/app/tools.py
"""
from __future__ import annotations

import json
from typing import Any, Optional

from langchain_core.tools import tool
from langchain_chroma import Chroma

from app.config import settings
from app import database as db


_vector_store: Chroma | None = None


def _set_vector_store(vs: Chroma):
    global _vector_store
    _vector_store = vs


@tool
def retrieve_from_documents(query: str) -> str:
    """Search the clinical trial document corpus. Use for questions about trial methodology, results, adverse events, dosing, or inclusion criteria. Input: a search query string."""
    if _vector_store is None:
        return "Vector store not initialised."
    retriever = _vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.top_k},
    )
    docs = retriever.invoke(query)
    if not docs:
        return "NO_RESULTS: No relevant passages found."
    parts = []
    for i, doc in enumerate(docs, 1):
        src = doc.metadata.get("source_file", "unknown")
        page = doc.metadata.get("page", "?")
        parts.append(f"[SOURCE {i} | file={src} | page={page}]\n{doc.page_content.strip()}")
    return "\n\n---\n\n".join(parts)


@tool
def query_trial_database(query: str = "", status: str = "", indication: str = "", phase: str = "", sponsor: str = "", nct_number: str = "", trial_id: str = "") -> str:
    """Query structured metadata about clinical trials: phase, status, sponsor, indication, enrollment, endpoints, NCT number. Pass parameters directly, e.g. status='active', indication='lung cancer', trial_id='CT-001'."""
    # Build params from direct kwargs first
    params: dict = {}
    if status:
        params["status"] = status
    if indication:
        params["indication"] = indication
    if phase:
        params["phase"] = phase
    if sponsor:
        params["sponsor"] = sponsor
    if nct_number:
        params["nct_number"] = nct_number

    # If trial_id given, look up directly
    if trial_id:
        row = db.get_trial_by_id(trial_id)
        return json.dumps(row, indent=2) if row else f"No trial found with id '{trial_id}'."

    # If query string given, try to parse it as JSON
    if query and not params:
        try:
            params = json.loads(query)
        except json.JSONDecodeError:
            params = {"trial_id": query.strip()}
            tid = params.pop("trial_id", None)
            if tid:
                row = db.get_trial_by_id(tid)
                return json.dumps(row, indent=2) if row else f"No trial found with id '{tid}'."

    allowed = ("indication", "phase", "status", "sponsor", "nct_number")
    rows = db.query_trials(**{k: v for k, v in params.items() if k in allowed})
    return json.dumps(rows, indent=2) if rows else "No matching trials found."

@tool
def web_search(query: str) -> str:
    """Search the internet for recent FDA or EMA regulatory updates, drug approvals, or clinical guidelines. Input: a search query string."""
    try:
        from langchain_community.tools.tavily_search import TavilySearchResults
        tavily = TavilySearchResults(max_results=4, tavily_api_key=settings.tavily_api_key)
        results = tavily.invoke(query)
        if not results:
            return "No web results found."
        return "\n\n---\n\n".join(
            f"URL: {r.get('url','')}\n{r.get('content','')[:500]}" for r in results
        )
    except Exception:
        return "Web search unavailable. Add TAVILY_API_KEY to .env to enable it."


def build_tools(vector_store: Chroma) -> list:
    _set_vector_store(vector_store)
    return [retrieve_from_documents, query_trial_database, web_search]