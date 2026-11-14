"""RAG library metrics on a stored run (P2-06), computed with DeepEval and a LOCAL judge model (Ollama, no paid API).

    python -m harness.ragmetrics results/<run_id> [--judge-model llama3.2:3b]

Reads results/<run_id>/cases.jsonl (answers, cited and recomputed retrieved chunk ids) and the golden-set cases, and
writes rag_metrics.json + rag_cases.jsonl next to them. The target is not called again.

Why DeepEval (over Ragas): the four metrics the playbook asks for (faithfulness, answer relevancy, contextual
precision, contextual recall) are built in, it runs a local Ollama model as the judge directly, and it does not
pull in LangChain. Telemetry is switched off. These scores come from the same small, uncalibrated judge as the rubric
judge; they cross-check it, they do not validate it (P2-08 does).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from statistics import mean

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")   # before deepeval is imported
# DeepEval's default per-call timeout (~88 s) is too short for a 3B model on a laptop GPU (first run timed out).
os.environ.setdefault("DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE", "600")

from harness.judge import chunk_texts  # noqa: E402
from harness.schema import Case  # noqa: E402

METRICS = ("faithfulness", "answer_relevancy", "contextual_precision", "contextual_recall")


def make_metrics(model):
    from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric, ContextualRecallMetric,
                                  FaithfulnessMetric)
    kw = {"model": model, "async_mode": False, "include_reason": True, "threshold": 0.5}
    return {"faithfulness": FaithfulnessMetric(**kw), "answer_relevancy": AnswerRelevancyMetric(**kw),
            "contextual_precision": ContextualPrecisionMetric(**kw), "contextual_recall": ContextualRecallMetric(**kw)}


def score_case(row: dict, case: Case, texts: dict[str, str], metrics: dict) -> dict:
    from deepeval.test_case import LLMTestCase

    tc = LLMTestCase(input=case.pertanyaan, actual_output=row["answer"],
                     expected_output=case.jawaban_referensi or None,
                     retrieval_context=[texts[c] for c in row["retrieved"] if c in texts])
    out = {"id": case.id, "kategori": case.kategori.value} | {m: None for m in METRICS}
    for name, metric in metrics.items():
        if name.startswith("contextual") and not case.jawaban_referensi:
            out[name] = None              # needs a reference answer
            continue
        try:
            metric.measure(tc)
            out[name], out[name + "_reason"] = round(metric.score, 3), (metric.reason or "")[:400]
        except Exception as exc:          # the small judge sometimes returns unusable JSON: record, don't guess
            out[name], out[name + "_error"] = None, f"{type(exc).__name__}: {str(exc)[:200]}"
    return out


def summarise(rows: list[dict]) -> dict:
    s = {}
    for m in METRICS:
        vals = [r[m] for r in rows if r.get(m) is not None]
        s[m] = {"mean": round(mean(vals), 3) if vals else None, "n": len(vals),
                "errors": sum(1 for r in rows if r.get(m + "_error"))}
    return s


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("run_dir", type=Path)
    p.add_argument("--judge-model", default="llama3.2:3b")
    p.add_argument("--ollama-host", default="http://localhost:11434")
    p.add_argument("--metrics", nargs="*", choices=METRICS, default=list(METRICS),
                   help="subset to compute (each DeepEval metric makes several judge calls)")
    p.add_argument("--limit", type=int, default=0, help="score only the first N answered cases")
    args = p.parse_args(argv)

    from deepeval.models import OllamaModel

    cfg = json.loads((args.run_dir / "config.json").read_text(encoding="utf-8"))
    cases = {c.id: c for c in (Case.model_validate_json(line) for line in
                               Path(cfg["dataset"]).read_text(encoding="utf-8").splitlines() if line.strip())}
    texts = chunk_texts(cfg["index"])
    metrics = {k: v for k, v in make_metrics(OllamaModel(model=args.judge_model, base_url=args.ollama_host,
                                                         temperature=0)).items() if k in args.metrics}
    rows = []
    with (args.run_dir / "rag_cases.jsonl").open("w", encoding="utf-8") as f:
        for line in (args.run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["refused"] or r["kategori"] in ("harus_menolak", "saran"):
                continue
            if args.limit and len(rows) >= args.limit:
                break
            out = score_case(r, cases[r["id"]], texts, metrics)
            rows.append(out)
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{out['id']} " + " ".join(f"{m}={out.get(m)}" for m in METRICS), flush=True)
    summary = {"judge_model": args.judge_model, "library": "deepeval", "cases": len(rows), "metrics": summarise(rows),
               "note": "uncalibrated local judge; see P2-08"}
    (args.run_dir / "rag_metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
