# ClinIQ — RAG-Powered Clinical Document Q&A Agent

An AI agent that automates information retrieval from clinical research documents
using Retrieval-Augmented Generation (RAG) and LLM-based reasoning.

---

## Architecture

```
Clinical Trial PDFs
        │
        ▼
  ┌─────────────┐
  │  Ingestion  │  PyPDF → RecursiveTextSplitter → OpenAI Embeddings
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐         ┌──────────────────┐
  │  ChromaDB   │◄────────│  Vector Store     │
  └──────┬──────┘         └──────────────────┘
         │
         │   ┌─────────────────────────────────────────────────────┐
         │   │               ReAct Agent Loop                       │
         │   │                                                       │
         ├──►│  Tool 1: retrieve_from_documents  (RAG / ChromaDB)  │
         │   │  Tool 2: query_trial_database     (SQLite metadata)  │
         │   │  Tool 3: web_search               (Tavily API)       │
         │   │                                                       │
         │   │  Guardrails: citation check · confidence scoring     │
         │   └─────────────────────────────────────────────────────┘
         │
         ▼
  ┌──────────────────┐
  │  CLI  /  FastAPI │  ← user interface
  └──────────────────┘
```

---

## Project Structure

```
cliniq/
├── app/
│   ├── __init__.py
│   ├── config.py          # Settings loaded from .env
│   ├── ingestion.py       # PDF → chunks → ChromaDB
│   ├── database.py        # SQLite trial metadata store
│   ├── tools.py           # LangChain tool definitions
│   ├── guardrails.py      # Citation + confidence guardrails
│   ├── agent.py           # ReAct agent orchestration
│   ├── server.py          # FastAPI REST server
│   └── cli.py             # Interactive CLI
├── data/
│   └── sample_pdfs/       # ← PUT YOUR PDFs HERE
├── database/              # SQLite file lives here (auto-created)
├── evaluation/
│   └── eval_suite.py      # 50-question ground-truth test suite
├── scripts/
│   └── ingest.py          # Ingestion CLI script
├── tests/
│   ├── test_guardrails.py
│   └── test_database.py
├── .env.example
├── requirements.txt
└── pyproject.toml
```

---

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.10 – 3.12 |
| pip | ≥ 23 |
| OpenAI API key | Required |
| Tavily API key | Optional (web search) |

---

## Setup & Run — Step by Step

### Step 1 — Clone / unzip

```bash
unzip cliniq.zip
cd cliniq
```

### Step 2 — Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in at minimum:

```
OPENAI_API_KEY=sk-...
```

Optionally add a Tavily key for web search:

```
TAVILY_API_KEY=tvly-...
```

### Step 5 — Add your clinical trial PDFs

Drop one or more PDF files into `data/sample_pdfs/`.

> **Free sources for test PDFs:**
> - [ClinicalTrials.gov](https://clinicaltrials.gov) → search any trial → "Study Documents"
> - [PubMed Open Access](https://pubmed.ncbi.nlm.nih.gov) → filter Full Text → download PDF
> - [FDA Drug Approval Packages](https://www.fda.gov/drugs/drug-approvals-and-databases/drugs-fda-data-files)
> - [EMA Assessment Reports](https://www.ema.europa.eu/en/medicines)

### Step 6 — Run ingestion (build the vector store)

```bash
python scripts/ingest.py
```

To rebuild from scratch (e.g. after changing PDFs):

```bash
python scripts/ingest.py --reset
```

This step:
1. Loads and chunks all PDFs in `data/sample_pdfs/`
2. Embeds them with OpenAI `text-embedding-3-small`
3. Persists vectors to `data/chroma_db/`
4. Seeds the SQLite trial metadata database

### Step 7A — Run the interactive CLI

```bash
python -m app.cli
```

Example session:

```
You: What were the adverse events reported in the trial?
You: Which trials are currently in Phase III?
You: What is the primary endpoint for CT-001?
You: exit
```

### Step 7B — Run the REST API server

```bash
uvicorn app.server:app --reload --port 8000
```

Then open:
- **Swagger UI**: http://localhost:8000/docs
- **Health check**: http://localhost:8000/health

Example API call:

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What were the inclusion criteria for the lung cancer trial?"}'
```

---

## Running Tests

```bash
# Unit tests (no API key required)
pytest tests/ -v

# Evaluation suite (requires OpenAI key + ingested vector store)
python evaluation/eval_suite.py --report results.json

# Run only metadata questions
python evaluation/eval_suite.py --ids m01 m02 m03 --report meta_results.json
```

---

## Configuration Reference

All settings are in `.env`. Defaults are shown below.

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | **Required** |
| `TAVILY_API_KEY` | — | Optional web search |
| `LLM_MODEL` | `gpt-4o-mini` | LLM for agent reasoning |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `CHUNK_SIZE` | `800` | Token chunk size for splitting |
| `CHUNK_OVERLAP` | `150` | Overlap between chunks |
| `TOP_K_RETRIEVAL` | `5` | Documents returned per query |
| `CONFIDENCE_THRESHOLD` | `0.35` | Min cosine similarity for retrieval |
| `CHROMA_PERSIST_DIR` | `./data/chroma_db` | Vector store location |
| `SQL_DB_PATH` | `./database/trials.db` | SQLite DB path |
| `PDF_DIR` | `./data/sample_pdfs` | PDF input directory |

---

## Key Design Decisions

**RAG with citation enforcement** — every agent response must cite the
`[SOURCE N | file=… | page=…]` labels returned by the retrieval tool,
making answers traceable to exact document pages.

**Confidence scoring** — answers containing hedge phrases ("I'm not sure",
"cannot confirm", "NO_RESULTS") are automatically flagged for human review
rather than returned silently.

**Tool routing via ReAct** — the agent independently decides whether a
question needs document retrieval, structured SQL lookup, or a live web
search, then self-corrects based on tool observations.

**Chunking strategy** — `RecursiveCharacterTextSplitter` with 800-char
chunks and 150-char overlap strikes the best precision/recall balance for
clinical text; tune `CHUNK_SIZE` and `CHUNK_OVERLAP` if accuracy drops.

---

## Improving Accuracy

1. **Increase `TOP_K_RETRIEVAL`** (e.g. 8) for broader recall.
2. **Lower `CONFIDENCE_THRESHOLD`** (e.g. 0.25) if too many queries return no results.
3. **Switch to `text-embedding-3-large`** for richer embeddings (higher cost).
4. **Switch LLM to `gpt-4o`** for better multi-step reasoning (higher cost).
5. **Re-run `eval_suite.py`** after each change to measure delta.
