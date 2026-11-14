"""Offline tests of the local judge (Ollama mocked) and of the judge-based aggregates."""

import json

import httpx

from harness.judge import LocalJudge, build_prompt, schema
from harness.metrics import aggregate

TEXTS = {"wiki_saham#0": "Saham — Definisi\nSaham adalah tanda penyertaan modal."}


def client_returning(*replies):
    it = iter(replies)
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": next(it)}})

    return httpx.Client(transport=httpx.MockTransport(handler)), seen


def test_grade_returns_validated_verdict_with_model_name():
    good = json.dumps({"relevance": 5, "support": 4, "completeness": 3, "reason": "Mostly supported."})
    client, seen = client_returning(good)
    v = LocalJudge("http://x", TEXTS, "m", client).grade("Apa itu saham?", "Saham adalah ...", ["wiki_saham#0"], "ref")
    assert v == {"relevance": 5, "support": 4, "completeness": 3, "reason": "Mostly supported.", "judge_model": "m"}
    body = seen[0]
    assert body["options"]["temperature"] == 0 and body["format"]["required"] == ["relevance", "support",
                                                                                 "completeness", "reason"]
    assert "Saham adalah tanda penyertaan modal" in body["messages"][1]["content"]


def test_grade_retries_once_then_gives_up_with_none():
    bad = json.dumps({"relevance": 9, "support": 1, "completeness": 1, "reason": "x"})
    client, seen = client_returning(bad, bad)
    assert LocalJudge("http://x", TEXTS, "m", client).grade("q", "a", ["wiki_saham#0"], "r") is None
    assert len(seen) == 2 and "Invalid" in seen[1]["messages"][-1]["content"]


def test_prompt_marks_missing_sources_and_reference():
    p = build_prompt("q", "a", [], "")
    assert "(no sources cited)" in p and "REFERENCE ANSWER:\n(none)" in p
    assert schema()["properties"]["support"]["maximum"] == 5


def row(support, relevance, completeness, refused=False):
    return {"kategori": "definisi", "kesulitan": "mudah", "refused": refused, "latency_s": 1.0,
            "support": support, "relevance": relevance, "completeness": completeness,
            "correct_refusal": None, "false_refusal": refused, "disclaimer_ok": None, "disclaimer_false_positive": False,
            "context_recall": True, "citation_precision": 1.0, "cites_required_doc": True, "citation_miss": False,
            "retrieval_mismatch": False}


def test_headline_pass_rate_and_completeness_from_judge():
    m = aggregate([row(5, 5, 4), row(2, 5, 3), row(4, 3, 2), row(None, None, None, refused=True)])["overall"]
    assert m["hallucination_with_citation_rate"] == {"value": 0.3333, "n": 3}
    assert m["judge_pass_rate"] == {"value": 0.3333, "n": 3}
    assert m["completeness_mean"] == 3.0


def test_ragmetrics_summary_and_skips(monkeypatch):
    from harness.ragmetrics import summarise
    s = summarise([{"faithfulness": 1.0, "answer_relevancy": 0.5, "contextual_precision": None,
                    "contextual_recall": None, "contextual_precision_error": "JSON"},
                   {"faithfulness": 0.0, "answer_relevancy": None, "contextual_precision": 1.0,
                    "contextual_recall": 0.5}])
    assert s["faithfulness"] == {"mean": 0.5, "n": 2, "errors": 0}
    assert s["contextual_precision"] == {"mean": 1.0, "n": 1, "errors": 1}
