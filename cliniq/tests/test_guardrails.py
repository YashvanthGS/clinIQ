"""
tests/test_guardrails.py
Unit tests for the guardrails module – no LLM calls required.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from app.guardrails import apply_guardrails, ClinIQResponse


class TestApplyGuardrails:

    def test_high_confidence_with_citation(self):
        text = (
            "[SOURCE 1 | file=trial_a.pdf | page=12]\n"
            "The primary endpoint was overall survival, with a median of 18.5 months."
        )
        resp = apply_guardrails(text)
        assert resp.confidence == "high"
        assert not resp.flagged_for_review
        assert len(resp.sources_cited) == 1

    def test_flagged_when_no_citation(self):
        text = "The trial enrolled 500 patients across three sites."
        resp = apply_guardrails(text, require_citations=True)
        assert resp.flagged_for_review
        assert "No document sources cited" in resp.flag_reason

    def test_no_citation_flag_when_disabled(self):
        text = "The trial enrolled 500 patients across three sites."
        resp = apply_guardrails(text, require_citations=False)
        # Should not be flagged for missing citations
        assert "No document sources cited" not in resp.flag_reason

    def test_low_confidence_flagged(self):
        text = (
            "[SOURCE 1 | file=x.pdf | page=3]\n"
            "I am not sure about this. I cannot confirm the exact dosing. "
            "It is unclear from the document."
        )
        resp = apply_guardrails(text)
        assert resp.confidence == "low"
        assert resp.flagged_for_review

    def test_medium_confidence(self):
        text = (
            "[SOURCE 2 | file=b.pdf | page=7]\n"
            "The trial used a 10mg dose. However, I'm not sure if this was the final regimen."
        )
        resp = apply_guardrails(text)
        assert resp.confidence == "medium"

    def test_multiple_sources_extracted(self):
        text = (
            "[SOURCE 1 | file=a.pdf | page=1] First finding.\n"
            "[SOURCE 2 | file=b.pdf | page=5] Second finding."
        )
        resp = apply_guardrails(text)
        assert len(resp.sources_cited) == 2

    def test_short_answer_flagged(self):
        resp = apply_guardrails("Yes.", require_citations=False)
        assert resp.flagged_for_review
        assert "too short" in resp.flag_reason

    def test_to_dict_keys(self):
        resp = apply_guardrails("[SOURCE 1 | file=x.pdf | page=1] A solid answer.")
        d = resp.to_dict()
        assert set(d.keys()) == {
            "answer", "sources_cited", "confidence",
            "flagged_for_review", "flag_reason"
        }


class TestNOResultsString:
    def test_no_results_flagged(self):
        text = "NO_RESULTS: No relevant passages found in the document corpus."
        resp = apply_guardrails(text)
        # Should be flagged due to uncertainty signal
        assert resp.flagged_for_review
