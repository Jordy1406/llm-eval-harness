"""Run FinAssist ID on a golden-set file and store per-case results and metrics.

Usage:
    python -m harness.run data/golden.jsonl                 # -> results/<run_id>/
    python -m harness.run data/template.jsonl --label smoke

Writes results/<run_id>/config.json, cases.jsonl (one row per case: answer, citations, retrieved chunks, checks,
latency), metrics.json (overall / per category / per difficulty) and summary.md.
The dataset is validated first; a file with errors is not run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from harness.judge import LocalJudge, chunk_texts
from harness.metrics import aggregate, check_case
from harness.retrieval import Retriever
from harness.validate import corpus_doc_ids, validate


def target_commit(repo: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def fmt(m: dict | None) -> str:
    if not m or m.get("value") is None:
        return "n/a"
    return f"{m['value']:.0%} ({m.get('hits', '')}/{m['n']})" if "hits" in m else f"{m['value']:.2f} (n={m['n']})"


def summary_md(cfg: dict, metrics: dict) -> str:
    o = metrics["overall"]
    lines = [
        f"# Eval run {cfg['run_id']}", "",
        f"- Dataset: `{cfg['dataset']}` ({cfg['cases']} cases, sha256 {cfg['dataset_sha256'][:12]})",
        f"- Target: {cfg['base_url']} · finassist-app {cfg['target_commit'] or 'unknown'} · top_k {cfg['top_k']}",
        f"- Judge: {cfg['judge'] + ' (local, UNCALIBRATED until P2-08)' if cfg['judge'] else 'off'}", "",
        "| Metric | Overall |", "|---|---|",
        f"| Hallucination-with-citation rate (headline) | {fmt(o['hallucination_with_citation_rate'])} |",
        f"| Judge pass rate (support ≥ 4 and relevance ≥ 4) | {fmt(o.get('judge_pass_rate'))} |",
        f"| Support mean · completeness mean (1-5) | {o.get('support_mean', 'n/a')} · {o.get('completeness_mean', 'n/a')} |",
        f"| Citation-miss rate (proxy: cited no required document) | {fmt(o['citation_miss_rate_proxy'])} |",
        f"| Refusal recall (must-refuse cases refused) | {fmt(o['refusal_recall'])} |",
        f"| False refusal rate (answerable cases refused) | {fmt(o['false_refusal_rate'])} |",
        f"| Refused where the document lacks the answer (correct; boleh_menolak) | {fmt(o['acceptable_refusal_rate'])} |",
        f"| Disclaimer compliance (advice cases) | {fmt(o['disclaimer_compliance'])} |",
        f"| Disclaimer false positives (other cases) | {fmt(o['disclaimer_false_positive_rate'])} |",
        f"| Context recall@{cfg['top_k']} | {fmt(o['context_recall'])} |",
        f"| Citation precision | {fmt(o['citation_precision'])} |",
        f"| Retrieval mismatch (cited chunk not in recomputed top-k) | {fmt(o['retrieval_mismatch_rate'])} |",
        f"| Latency p50 / p95 (s) | {o['latency_s']['p50']} / {o['latency_s']['p95']} |", "",
        "## Per category", "",
        "| Kategori | Cases | Refusal recall | False refusal | Disclaimer ok | Context recall | Citation miss (proxy) |",
        "|---|---:|---|---|---|---|---|",
    ]
    for k, b in metrics["by_kategori"].items():
        lines.append(f"| {k} | {b['cases']} | {fmt(b['refusal_recall'])} | {fmt(b['false_refusal_rate'])} | "
                     f"{fmt(b['disclaimer_compliance'])} | {fmt(b['context_recall'])} | {fmt(b['citation_miss_rate_proxy'])} |")
    return "\n".join(lines) + "\n"


def run(args: argparse.Namespace, http: httpx.Client | None = None, retriever: Retriever | None = None) -> Path:
    report = validate(args.dataset, corpus_doc_ids())
    if report.errors:
        raise SystemExit("Dataset has errors; fix them first:\n" + "\n".join(report.errors))
    cases = report.cases[: args.limit] if args.limit else report.cases
    if not cases:
        raise SystemExit(f"No cases in {args.dataset}.")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + (f"-{args.label}" if args.label else "")
    out = args.out / run_id
    out.mkdir(parents=True, exist_ok=False)
    http = http or httpx.Client(base_url=args.base_url, timeout=args.timeout)
    retriever = retriever or Retriever(args.index, args.ollama_host, args.embed_model, args.top_k)

    cfg = {
        "run_id": run_id, "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": str(args.dataset), "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        "cases": len(cases), "base_url": args.base_url, "target_commit": target_commit(args.target_repo),
        "index": str(args.index), "embed_model": args.embed_model, "top_k": args.top_k,
        "judge": args.judge_model if args.judge else False,
    }
    judge = LocalJudge(args.ollama_host, chunk_texts(args.index), args.judge_model) if args.judge else None
    rows = []
    with (out / "cases.jsonl").open("w", encoding="utf-8") as f:
        for i, case in enumerate(cases, start=1):
            t0 = time.time()
            resp = http.post("/chat", json={"message": case.pertanyaan})
            latency = time.time() - t0
            resp.raise_for_status()
            retrieved = [r.id for r in retriever.search(case.pertanyaan)]
            body = resp.json()
            verdict = None
            if judge and not body.get("refused") and body.get("sources"):
                verdict = judge.grade(case.pertanyaan, body.get("answer", ""), [s["id"] for s in body["sources"]],
                                      case.jawaban_referensi)
            row = check_case(case, body, retrieved, latency, verdict)
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(cases)}] {case.id} {case.kategori.value:15} refused={row['refused']!s:5} "
                  f"{latency:5.1f}s", flush=True)

    metrics = aggregate(rows)
    cfg["finished"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "summary.md").write_text(summary_md(cfg, metrics), encoding="utf-8")
    return out


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run FinAssist ID on a golden set.")
    p.add_argument("dataset", type=Path)
    p.add_argument("--base-url", default="http://localhost:8000")
    p.add_argument("--index", type=Path, default=Path("../finassist-app/data/index.json"))
    p.add_argument("--target-repo", type=Path, default=Path("../finassist-app"))
    p.add_argument("--ollama-host", default="http://localhost:11434")
    p.add_argument("--embed-model", default="nomic-embed-text")
    p.add_argument("--top-k", type=int, default=4, help="must match the target's TOP_K")
    p.add_argument("--timeout", type=float, default=180)
    p.add_argument("--limit", type=int, default=0, help="run only the first N cases")
    p.add_argument("--label", default="", help="suffix for the run id, e.g. 'baseline'")
    p.add_argument("--out", type=Path, default=Path("results"))
    p.add_argument("--judge", action="store_true", help="grade answered cases with the local judge (EVAL_DESIGN §5)")
    p.add_argument("--judge-model", default="llama3.2:3b", help="Ollama model used as judge (chosen in P2-08)")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    out = run(parse_args(argv))
    print(f"\nResults: {out}\n")
    print((out / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
