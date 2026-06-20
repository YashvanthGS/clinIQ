"""
cliniq/app/server.py
FastAPI server — serves both the API and the web UI.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import settings
from app import database as db
from app.ingestion import load_vector_store
from app.agent import build_agent, query as agent_query

_state: Dict[str, Any] = {}
STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.seed_database()
    vs = load_vector_store()
    _state["agent"] = build_agent(vs)
    yield
    _state.clear()


app = FastAPI(
    title="ClinIQ",
    description="RAG-Powered Clinical Document Q&A Agent",
    version="1.0.0",
    lifespan=lifespan,
)


class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str
    sources_cited: List[str]
    confidence: str
    flagged_for_review: bool
    flag_reason: str


@app.get("/health")
def health():
    return {"status": "ok", "model": settings.llm_model}


@app.post("/query", response_model=QueryResponse)
def ask(req: QueryRequest):
    agent_exec = _state.get("agent")
    if agent_exec is None:
        raise HTTPException(503, "Agent not initialised.")
    response = agent_query(agent_exec, req.question)
    return response.to_dict()


@app.get("/trials", response_model=List[Dict[str, Any]])
def list_trials(
    indication: Optional[str] = Query(None),
    phase: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    sponsor: Optional[str] = Query(None),
):
    return db.query_trials(indication=indication, phase=phase,
                           status=status, sponsor=sponsor)


@app.get("/trials/{trial_id}", response_model=Dict[str, Any])
def get_trial(trial_id: str):
    row = db.get_trial_by_id(trial_id)
    if not row:
        raise HTTPException(404, f"Trial '{trial_id}' not found.")
    return row


# Serve the web UI — must be last
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
def serve_ui():
    return FileResponse(str(STATIC_DIR / "index.html"))
