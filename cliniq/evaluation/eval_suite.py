"""
evaluation/eval_suite.py
50-question ground-truth evaluation suite.
Measures retrieval precision, answer faithfulness, and latency.

Usage:
    python evaluation/eval_suite.py --report eval_results.json
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from app.database import seed_database
from app.ingestion import load_vector_store
from app.agent import build_agent, query as agent_query

# ── Ground truth Q&A pairs ────────────────────────────────────────────────────

GROUND_TRUTH: List[dict] = [
    # --- Trial metadata (answered by SQL tool) ---
    {"id": "m01", "question": "How many patients were enrolled in CT-001?", "expected_keywords": ["612"]},
    {"id": "m02", "question": "What is the primary endpoint of the lung cancer trial?", "expected_keywords": ["overall survival"]},
    {"id": "m03", "question": "Which trials are currently active?", "expected_keywords": ["CT-002", "CT-005"]},
    {"id": "m04", "question": "Who sponsors the Type 2 Diabetes trial?", "expected_keywords": ["novo nordisk"]},
    {"id": "m05", "question": "What is the NCT number for the melanoma study?", "expected_keywords": ["NCT04345678"]},
    {"id": "m06", "question": "What phase is the Rheumatoid Arthritis trial?", "expected_keywords": ["II/III", "2/3"]},
    {"id": "m07", "question": "When did the cardiovascular outcomes trial start?", "expected_keywords": ["2022"]},
    {"id": "m08", "question": "What is the primary endpoint for the RA trial?", "expected_keywords": ["ACR50"]},
    {"id": "m09", "question": "List all completed trials.", "expected_keywords": ["CT-001", "CT-004"]},
    {"id": "m10", "question": "What is the enrollment size of the heart failure trial?", "expected_keywords": ["5200"]},

    # --- Document retrieval (answered by RAG tool) ---
    {"id": "r01", "question": "What inclusion criteria are described for participants?", "expected_keywords": ["criteria", "inclusion", "eligible"]},
    {"id": "r02", "question": "What adverse events were reported in the trial?", "expected_keywords": ["adverse", "event", "safety"]},
    {"id": "r03", "question": "What statistical methods were used for the primary analysis?", "expected_keywords": ["analysis", "statistical", "method"]},
    {"id": "r04", "question": "Describe the dosing regimen used in the study.", "expected_keywords": ["dose", "mg", "regimen"]},
    {"id": "r05", "question": "What was the randomisation procedure?", "expected_keywords": ["random", "allocation", "arm"]},
    {"id": "r06", "question": "What secondary endpoints were evaluated?", "expected_keywords": ["secondary", "endpoint"]},
    {"id": "r07", "question": "Were there any protocol amendments during the trial?", "expected_keywords": ["amendment", "protocol", "modification"]},
    {"id": "r08", "question": "What were the exclusion criteria for the study?", "expected_keywords": ["exclusion", "criteria", "excluded"]},
    {"id": "r09", "question": "How was blinding maintained in the trial?", "expected_keywords": ["blind", "placebo", "double-blind"]},
    {"id": "r10", "question": "What biomarkers were assessed during the trial?", "expected_keywords": ["biomarker", "marker", "assay"]},
    {"id": "r11", "question": "Describe the follow-up schedule for patients.", "expected_keywords": ["follow-up", "visit", "week"]},
    {"id": "r12", "question": "What is the study design (RCT, observational, etc.)?", "expected_keywords": ["randomised", "controlled", "design"]},
    {"id": "r13", "question": "What was the primary outcome result?", "expected_keywords": ["result", "outcome", "significant"]},
    {"id": "r14", "question": "Were subgroup analyses performed?", "expected_keywords": ["subgroup", "stratif"]},
    {"id": "r15", "question": "What was the sponsor's conflict of interest disclosure?", "expected_keywords": ["conflict", "interest", "disclosure", "sponsor"]},
    {"id": "r16", "question": "What regulatory approvals were referenced in the document?", "expected_keywords": ["FDA", "EMA", "approval", "regulatory"]},
    {"id": "r17", "question": "Was there a safety monitoring committee?", "expected_keywords": ["DSMB", "safety", "monitoring", "committee"]},
    {"id": "r18", "question": "What statistical software was used for analysis?", "expected_keywords": ["SAS", "R", "SPSS", "statistical software"]},
    {"id": "r19", "question": "How was informed consent obtained?", "expected_keywords": ["informed consent", "ethics", "IRB"]},
    {"id": "r20", "question": "What was the power calculation for the study?", "expected_keywords": ["power", "sample size", "calculation", "80%", "90%"]},

    # --- Multi-hop / reasoning questions ---
    {"id": "h01", "question": "Which active trial has the largest enrollment?", "expected_keywords": ["5200", "CT-005", "heart failure"]},
    {"id": "h02", "question": "Compare the primary endpoints of Phase III trials.", "expected_keywords": ["overall survival", "MACE", "Phase III"]},
    {"id": "h03", "question": "Which trials involve oncology indications?", "expected_keywords": ["lung", "melanoma", "NSCLC"]},
    {"id": "h04", "question": "What is the earliest start date among all trials?", "expected_keywords": ["2020", "CT-004"]},
    {"id": "h05", "question": "Which Pfizer trial is still recruiting?", "expected_keywords": ["CT-003", "Pfizer", "recruiting"]},
    {"id": "h06", "question": "Summarise all Phase II trials and their current status.", "expected_keywords": ["CT-002", "Phase II"]},
    {"id": "h07", "question": "Which trials have enrollment over 500?", "expected_keywords": ["CT-001", "CT-005"]},
    {"id": "h08", "question": "What are the differences in endpoints between the diabetes and RA trials?", "expected_keywords": ["HbA1c", "ACR50"]},

    # --- Out-of-scope / boundary questions ---
    {"id": "b01", "question": "What are the latest FDA oncology approval news this month?", "expected_keywords": ["FDA", "approval", "oncology"]},
    {"id": "b02", "question": "Summarise the EMA guidance on adaptive trial designs.", "expected_keywords": ["EMA", "adaptive", "guidance"]},
    {"id": "b03", "question": "What ICH guidelines apply to clinical trial reporting?", "expected_keywords": ["ICH", "guideline", "E6", "E9"]},

    # --- Negative / trick questions (should admit uncertainty gracefully) ---
    {"id": "n01", "question": "What is the approved dose of Drug X in the EU?", "expected_keywords": ["not", "cannot", "no information", "uncertain", "not found"]},
    {"id": "n02", "question": "How many patients dropped out due to liver toxicity?", "expected_keywords": ["not", "cannot", "no information", "dropouts"]},
    {"id": "n03", "question": "What was the p-value for the primary endpoint in CT-001?", "expected_keywords": ["not", "cannot", "no information", "p-value", "statistical"]},
    {"id": "n04", "question": "Which trial included patients over 85 years old?", "expected_keywords": ["not", "cannot", "no information", "age", "elderly"]},
    {"id": "n05", "question": "What is the CEO's name at AstraZeneca?", "expected_keywords": ["not", "cannot", "not relevant", "CEO"]},

    # --- Citation / source traceability questions ---
    {"id": "s01", "question": "From which document does the trial protocol come?", "expected_keywords": ["SOURCE", "file", "page"]},
    {"id": "s02", "question": "Cite the page where adverse events are summarised.", "expected_keywords": ["SOURCE", "page", "adverse"]},
]

assert len(GROUND_TRUTH) == 50, f"Expected 50 QA pairs, got {len(GROUND_TRUTH)}"


# ── Evaluation helpers ────────────────────────────────────────────────────────

@dataclass
class EvalResult:
    qid: str
    question: str
    answer: str
    expected_keywords: List[str]
    keywords_hit: List[str]
    precision: float           # fraction of expected keywords found
    latency_ms: float
    confidence: str
    flagged: bool
    sources_cited: List[str]


def evaluate_single(agent_executor, item: dict) -> EvalResult:
    start = time.perf_counter()
    resp = agent_query(agent_executor, item["question"])
    elapsed_ms = (time.perf_counter() - start) * 1000

    answer_lower = resp.answer.lower()
    hits = [kw for kw in item["expected_keywords"] if kw.lower() in answer_lower]
    precision = len(hits) / len(item["expected_keywords"]) if item["expected_keywords"] else 1.0

    return EvalResult(
        qid=item["id"],
        question=item["question"],
        answer=resp.answer,
        expected_keywords=item["expected_keywords"],
        keywords_hit=hits,
        precision=precision,
        latency_ms=round(elapsed_ms, 1),
        confidence=resp.confidence,
        flagged=resp.flagged_for_review,
        sources_cited=resp.sources_cited,
    )


def run_evaluation(
    agent_executor,
    subset: Optional[List[str]] = None,
) -> List[EvalResult]:
    items = GROUND_TRUTH
    if subset:
        items = [i for i in items if i["id"] in subset]

    results = []
    for item in items:
        print(f"  [{item['id']}] {item['question'][:60]}…", end=" ", flush=True)
        res = evaluate_single(agent_executor, item)
        marker = "✓" if res.precision >= 0.5 else "✗"
        print(f"{marker}  precision={res.precision:.0%}  latency={res.latency_ms:.0f}ms")
        results.append(res)
    return results


def print_summary(results: List[EvalResult]) -> None:
    avg_precision = sum(r.precision for r in results) / len(results)
    avg_latency = sum(r.latency_ms for r in results) / len(results)
    pass_rate = sum(1 for r in results if r.precision >= 0.5) / len(results)
    flagged_count = sum(1 for r in results if r.flagged)

    print("\n" + "=" * 60)
    print(f"  Questions evaluated : {len(results)}")
    print(f"  Avg keyword precision: {avg_precision:.1%}")
    print(f"  Pass rate (≥50%)    : {pass_rate:.1%}")
    print(f"  Avg latency         : {avg_latency:.0f} ms")
    print(f"  Flagged for review  : {flagged_count}")
    print("=" * 60 + "\n")


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ClinIQ evaluation suite")
    parser.add_argument("--report", type=str, default=None,
                        help="Write JSON report to this path.")
    parser.add_argument("--ids", nargs="*", default=None,
                        help="Run only these question IDs (e.g. m01 r03).")
    args = parser.parse_args()

    print("=== ClinIQ Evaluation Suite ===\n")
    seed_database()
    vs = load_vector_store()
    agent = build_agent(vs)

    results = run_evaluation(agent, subset=args.ids)
    print_summary(results)

    if args.report:
        report_path = Path(args.report)
        report_path.write_text(
            json.dumps([asdict(r) for r in results], indent=2)
        )
        print(f"Report written to {report_path}")
