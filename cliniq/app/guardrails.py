"""
cliniq/app/guardrails.py
Post-processing guardrails applied to every agent response:
  1. Citation enforcement  – every answer must reference at least one [SOURCE …] tag.
  2. Confidence flagging   – low-certainty or hedge-heavy answers are flagged for review.
  3. Response envelope     – wraps the raw LLM answer in a structured dict.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

# Patterns that signal the model is uncertain
_HEDGE_PATTERNS = re.compile(
    r"\b(I (am|'m) not sure|I don't know|unclear|uncertain|cannot (confirm|verify)|"
    r"no (information|data|results) (found|available)|insufficient|"
    r"NO_RESULTS|not (in|within) (the|my) (document|context|knowledge))\b",
    re.IGNORECASE,
)

# Pattern to detect that at least one source citation was included
_CITATION_RE = re.compile(r"\[SOURCE\s+\d+", re.IGNORECASE)

# Minimum character length we expect in a substantive answer
_MIN_ANSWER_LENGTH = 40


@dataclass
class ClinIQResponse:
    answer: str
    sources_cited: List[str] = field(default_factory=list)
    confidence: str = "high"          # "high" | "medium" | "low"
    flagged_for_review: bool = False
    flag_reason: str = ""

    def to_dict(self) -> dict:
        return {
            "answer": self.answer,
            "sources_cited": self.sources_cited,
            "confidence": self.confidence,
            "flagged_for_review": self.flagged_for_review,
            "flag_reason": self.flag_reason,
        }


def _extract_sources(text: str) -> List[str]:
    """Pull [SOURCE N | file=… | page=…] labels from the answer text."""
    return re.findall(r"\[SOURCE[^\]]+\]", text)


def _score_confidence(text: str) -> tuple[str, str]:
    """
    Return (confidence_level, reason).
    Heuristic: count hedge phrases; map to high/medium/low.
    """
    matches = _HEDGE_PATTERNS.findall(text)
    n = len(matches)
    if n == 0:
        return "high", ""
    if n == 1:
        return "medium", f"Hedging language detected: {matches}"
    return "low", f"Multiple uncertainty signals: {matches}"


def apply_guardrails(raw_answer: str, require_citations: bool = True) -> ClinIQResponse:
    """
    Apply post-processing guardrails to the raw agent answer.

    Args:
        raw_answer:        The raw string output from the LangChain agent.
        require_citations: If True, flag answers that cite no [SOURCE …] blocks.

    Returns:
        A ClinIQResponse with confidence score and review flag set.
    """
    sources = _extract_sources(raw_answer)
    confidence, hedge_reason = _score_confidence(raw_answer)

    flagged = False
    flag_reasons: list[str] = []

    # Rule 1: Citation check
    if require_citations and not sources and len(raw_answer) > _MIN_ANSWER_LENGTH:
        flagged = True
        flag_reasons.append(
            "No document sources cited. Answer may not be grounded in retrieved context."
        )

    # Rule 2: Low confidence
    if confidence == "low":
        flagged = True
        flag_reasons.append(hedge_reason)

    # Rule 3: Suspiciously short answer
    if len(raw_answer.strip()) < _MIN_ANSWER_LENGTH:
        flagged = True
        flag_reasons.append("Answer is too short to be reliable.")

    return ClinIQResponse(
        answer=raw_answer,
        sources_cited=sources,
        confidence=confidence,
        flagged_for_review=flagged,
        flag_reason="; ".join(flag_reasons),
    )
