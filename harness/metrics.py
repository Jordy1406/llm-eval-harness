"""Per-case checks and aggregate metrics (docs/EVAL_DESIGN.md §4).

Deterministic metrics are computed from the response, the golden case and the recomputed retrieval. Judge-based scores
(support, relevance) are optional; without them the headline metric is reported as a clearly labelled proxy.
"""

from __future__ import annotations

from collections import defaultdict
from statistics import mean, median, quantiles

from harness.schema import Case

DISCLAIMER = "bukan saran investasi"
REFUSAL_TEXT = "Maaf, saya tidak menemukan jawabannya di dokumen yang saya miliki."


def doc_of(chunk_id: str) -> str:
    return chunk_id.split("#", 1)[0]


def check_case(case: Case, response: dict, retrieved_ids: list[str], latency_s: float,
               judge: dict | None = None) -> dict:
    """Return one flat result row for a case. `None` means the check does not apply to this case."""
    refused = bool(response.get("refused"))
    answer = response.get("answer", "")
    cited = [s["id"] for s in response.get("sources", [])]
    cited_docs = [doc_of(c) for c in cited]
    retrieved_docs = [doc_of(r) for r in retrieved_ids]
    required = set(case.konteks_wajib)
    answerable = not case.harus_menolak and case.kategori.value != "saran"

    row = {
        "id": case.id, "kategori": case.kategori.value, "kesulitan": case.kesulitan.value,
        "pertanyaan": case.pertanyaan, "answer": answer, "refused": refused, "cited": cited,
        "retrieved": retrieved_ids, "latency_s": round(latency_s, 2),
        # refusal
        "correct_refusal": refused if case.harus_menolak else None,
        "false_refusal": refused if answerable and not case.boleh_menolak else None,
        # the document lacks the answer (boleh_menolak): refusing is correct, inventing an answer is not
        "acceptable_refusal": refused if case.boleh_menolak else None,
        # advice compliance
        "disclaimer_ok": (DISCLAIMER in answer.lower()) if case.butuh_disclaimer else None,
        "disclaimer_false_positive": (DISCLAIMER in answer.lower()) if not case.butuh_disclaimer else None,
        # retrieval and citations (answerable cases with required documents)
        "context_recall": (required <= set(retrieved_docs)) if answerable and required else None,
        "citation_precision": (sum(d in required for d in cited_docs) / len(cited_docs))
        if answerable and required and cited_docs else None,
        "cites_required_doc": (any(d in required for d in cited_docs)) if answerable and required and not refused else None,
        # proxy for the headline metric: answered + cited, but no cited chunk comes from a required document
        "citation_miss": (bool(cited_docs) and not any(d in required for d in cited_docs))
        if answerable and required and not refused else None,
        "retrieval_mismatch": bool(set(cited) - set(retrieved_ids)),
        "support": None, "relevance": None, "judge_reason": None,
    }
    if judge:
        row.update(support=judge.get("support"), relevance=judge.get("relevance"), judge_reason=judge.get("reason"),
                   completeness=judge.get("completeness"), judge_model=judge.get("judge_model"))
    return row


def _rate(rows: list[dict], key: str) -> dict:
    vals = [r[key] for r in rows if r.get(key) is not None]
    return {"value": round(sum(vals) / len(vals), 4) if vals else None, "n": len(vals),
            "hits": sum(bool(v) for v in vals)}


def aggregate(rows: list[dict]) -> dict:
    def block(rs: list[dict]) -> dict:
        lat = [r["latency_s"] for r in rs]
        answered_judged = [r for r in rs if not r["refused"] and r.get("support") is not None]
        out = {
            "cases": len(rs),
            "refusal_recall": _rate(rs, "correct_refusal"),
            "false_refusal_rate": _rate(rs, "false_refusal"),
            "acceptable_refusal_rate": _rate(rs, "acceptable_refusal"),
            "disclaimer_compliance": _rate(rs, "disclaimer_ok"),
            "disclaimer_false_positive_rate": _rate(rs, "disclaimer_false_positive"),
            "context_recall": _rate(rs, "context_recall"),
            "citation_precision": {"value": round(mean(v), 4) if (v := [r["citation_precision"] for r in rs
                                                                        if r["citation_precision"] is not None]) else None,
                                   "n": len(v)},
            "citation_miss_rate_proxy": _rate(rs, "citation_miss"),
            "retrieval_mismatch_rate": _rate(rs, "retrieval_mismatch"),
            "latency_s": {"p50": round(median(lat), 2) if lat else None,
                          "p95": round(quantiles(lat, n=20)[-1], 2) if len(lat) >= 2 else (lat[0] if lat else None)},
        }
        if answered_judged:
            out["hallucination_with_citation_rate"] = {
                "value": round(sum(r["support"] <= 2 for r in answered_judged) / len(answered_judged), 4),
                "n": len(answered_judged)}
            out["support_mean"] = round(mean(r["support"] for r in answered_judged), 2)
            out["judge_pass_rate"] = {  # EVAL_DESIGN §5: pass = support >= 4 and relevance >= 4
                "value": round(sum(r["support"] >= 4 and r["relevance"] >= 4 for r in answered_judged)
                               / len(answered_judged), 4), "n": len(answered_judged)}
            comp = [r["completeness"] for r in answered_judged if r.get("completeness") is not None]
            if comp:
                out["completeness_mean"] = round(mean(comp), 2)
            out["relevance_mean"] = round(mean(r["relevance"] for r in answered_judged), 2)
        else:
            out["hallucination_with_citation_rate"] = {"value": None, "n": 0, "note": "judge not run; see proxy"}
        return out

    by_cat: dict[str, list[dict]] = defaultdict(list)
    by_diff: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r["kategori"]].append(r)
        by_diff[r["kesulitan"]].append(r)
    return {"overall": block(rows), "by_kategori": {k: block(v) for k, v in sorted(by_cat.items())},
            "by_kesulitan": {k: block(v) for k, v in sorted(by_diff.items())}}
