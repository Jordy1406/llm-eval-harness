"""Grade the answers of a stored run with a local judge, without calling the target again (P2-08 preparation).

    python -m harness.rejudge results/<run_id> --cases data/golden.jsonl --judge-model llama3.2:3b

Writes results/<run_id>/judge_<model>.jsonl (one verdict per answered case) and judge_<model>.md (summary). The
verdicts are kept in their own file, never in cases.jsonl, so the manual labelling sheet stays blind (EVAL_DESIGN §6).
Judge scores are uncalibrated until P2-08 compares them with Jordy's labels.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from pathlib import Path

from harness.judge import LocalJudge, chunk_texts

ROOT = Path(__file__).resolve().parents[1]


def model_slug(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")


def run(run_dir: Path, cases_file: Path, judge: LocalJudge, log=print) -> list[dict]:
    refs = {json.loads(l)["id"]: json.loads(l).get("jawaban_referensi", "")
            for l in cases_file.read_text(encoding="utf-8").splitlines() if l.strip()}
    out = []
    rows = [json.loads(l) for l in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        if r.get("refused") or not r.get("cited"):
            continue
        t0 = time.time()
        v = judge.grade(r["pertanyaan"], r.get("answer", ""), r["cited"], refs.get(r["id"], ""))
        rec = {"id": r["id"], "kategori": r["kategori"], "seconds": round(time.time() - t0, 1),
               **(v or {"support": None, "relevance": None, "completeness": None, "reason": "judge returned no valid JSON",
                        "judge_model": judge.model})}
        out.append(rec)
        log(f"  {r['id']} support={rec['support']} relevance={rec['relevance']} completeness={rec['completeness']} "
            f"({rec['seconds']}s)")
    return out


def summary(verdicts: list[dict], model: str, run_dir: Path) -> str:
    ok = [v for v in verdicts if v["support"] is not None]
    passed = [v for v in ok if v["support"] >= 4 and v["relevance"] >= 4]
    low = [v for v in ok if v["support"] <= 2]
    mean = lambda k: f"{statistics.mean(v[k] for v in ok):.2f}" if ok else "n/a"  # noqa: E731
    lines = [f"# Judge `{model}` on run `{run_dir.name}`", "",
             "Uncalibrated until P2-08 (judge vs Jordy's manual labels). Not shown in the labelling sheet.", "",
             "| | Value |", "|---|---|",
             f"| Answered cases graded | {len(ok)} / {len(verdicts)} (invalid JSON: {len(verdicts) - len(ok)}) |",
             f"| Pass (support ≥ 4 and relevance ≥ 4) | {len(passed)} / {len(ok)} |",
             f"| Support ≤ 2 (hallucination-with-citation candidates) | {len(low)}: {', '.join(v['id'] for v in low) or '-'} |",
             f"| Mean support · relevance · completeness | {mean('support')} · {mean('relevance')} · {mean('completeness')} |",
             f"| Seconds per case (median) | {statistics.median(v['seconds'] for v in verdicts) if verdicts else 'n/a'} |"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="harness.rejudge")
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--cases", type=Path, default=ROOT / "data" / "golden.jsonl")
    ap.add_argument("--judge-model", default="llama3.2:3b")
    ap.add_argument("--ollama-host", default="http://localhost:11434")
    ap.add_argument("--index", type=Path, default=ROOT.parent / "finassist-app" / "data" / "index.json")
    args = ap.parse_args(argv)
    judge = LocalJudge(args.ollama_host, chunk_texts(args.index), args.judge_model)
    verdicts = run(args.run_dir, args.cases, judge)
    slug = model_slug(args.judge_model)
    (args.run_dir / f"judge_{slug}.jsonl").write_text(
        "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in verdicts), encoding="utf-8")
    text = summary(verdicts, args.judge_model, args.run_dir)
    (args.run_dir / f"judge_{slug}.md").write_text(text, encoding="utf-8")
    print("\n" + text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
