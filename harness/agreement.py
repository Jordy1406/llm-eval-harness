"""Agreement between two sets of rubric scores (P2-08): judge vs Jordy's labels, or judge vs judge.

    python -m harness.agreement labels/human.csv results/<run>/judge_qwen2-5-7b.jsonl --names manusia qwen7b
    python -m harness.agreement results/<run>/judge_llama3-2-3b.jsonl results/<run>/judge_qwen2-5-7b.jsonl

Inputs: a judge file from harness.rejudge (.jsonl) or a filled labelling sheet (.csv with support/relevance/
completeness columns; '-' or empty = not scored). Only cases scored in both are compared. Per dimension: exact
agreement, within-1, mean absolute difference, Cohen's kappa and quadratic-weighted kappa (EVAL_DESIGN §6), plus the
pass/fail decision (support >= 4 and relevance >= 4) and the largest disagreements.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

DIMS = ("support", "relevance", "completeness")


def load(path: Path) -> dict[str, dict]:
    rows = {}
    if path.suffix == ".csv":
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                scores = {d: int(r[d]) for d in DIMS if (r.get(d) or "").strip().isdigit()}
                if len(scores) == len(DIMS):
                    rows[r["id"]] = {**scores, "note": r.get("catatan_label", "")}
    else:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if all(isinstance(r.get(d), int) for d in DIMS):
                    rows[r["id"]] = {**{d: r[d] for d in DIMS}, "note": r.get("reason", "")}
    return rows


def kappa(a: list[int], b: list[int], k: int = 5, weighted: bool = False) -> float | None:
    """Cohen's kappa for ratings 1..k; quadratic weights when weighted=True. None when undefined."""
    n = len(a)
    if n == 0:
        return None
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x - 1][y - 1] += 1
    ra = [sum(row) for row in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2 / (k - 1) ** 2) if weighted else (0.0 if i == j else 1.0)
            num += w * obs[i][j]
            den += w * ra[i] * cb[j] / n
    return None if den == 0 else round(1 - num / den, 3)


def passed(s: dict) -> int:
    return int(s["support"] >= 4 and s["relevance"] >= 4)


def compare(a: dict[str, dict], b: dict[str, dict]) -> dict:
    ids = sorted(set(a) & set(b))
    out = {"n": len(ids), "only_a": sorted(set(a) - set(b)), "only_b": sorted(set(b) - set(a)), "dims": {}}
    for d in DIMS:
        x, y = [a[i][d] for i in ids], [b[i][d] for i in ids]
        n = len(ids) or 1
        out["dims"][d] = {"exact": round(sum(p == q for p, q in zip(x, y)) / n, 3),
                          "within_1": round(sum(abs(p - q) <= 1 for p, q in zip(x, y)) / n, 3),
                          "mae": round(sum(abs(p - q) for p, q in zip(x, y)) / n, 2),
                          "kappa": kappa(x, y), "weighted_kappa": kappa(x, y, weighted=True)}
    pa, pb = [passed(a[i]) + 1 for i in ids], [passed(b[i]) + 1 for i in ids]
    out["pass"] = {"agree": round(sum(p == q for p, q in zip(pa, pb)) / (len(ids) or 1), 3), "kappa": kappa(pa, pb, k=2),
                   "a_pass": sum(p == 2 for p in pa), "b_pass": sum(q == 2 for q in pb)}
    gaps = sorted(ids, key=lambda i: -sum(abs(a[i][d] - b[i][d]) for d in DIMS))
    out["largest"] = [(i, a[i], b[i]) for i in gaps[:10] if any(a[i][d] != b[i][d] for d in DIMS)]
    return out


def report(res: dict, name_a: str, name_b: str) -> str:
    f = lambda v: "n/a" if v is None else f"{v}"  # noqa: E731
    lines = [f"# Agreement: {name_a} vs {name_b}", "", f"Cases scored by both: {res['n']}"
             + (f" (only {name_a}: {len(res['only_a'])}, only {name_b}: {len(res['only_b'])})"
                if res["only_a"] or res["only_b"] else ""), "",
             "| Dimension | Exact | Within 1 | Mean abs. diff | Cohen's κ | Weighted κ |", "|---|---:|---:|---:|---:|---:|"]
    for d, m in res["dims"].items():
        lines.append(f"| {d} | {m['exact']:.0%} | {m['within_1']:.0%} | {m['mae']} | {f(m['kappa'])} | {f(m['weighted_kappa'])} |")
    p = res["pass"]
    lines += ["", f"**Pass/fail (support ≥ 4 and relevance ≥ 4):** agree {p['agree']:.0%}, κ {f(p['kappa'])}; "
                  f"{name_a} passes {p['a_pass']}, {name_b} passes {p['b_pass']}.", "",
              "## Largest disagreements (support / relevance / completeness)", "",
              f"| Case | {name_a} | {name_b} | {name_b} note |", "|---|---|---|---|"]
    for i, x, y in res["largest"]:
        lines.append(f"| {i} | {x['support']}/{x['relevance']}/{x['completeness']} | "
                     f"{y['support']}/{y['relevance']}/{y['completeness']} | {(y['note'] or '')[:100].replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="harness.agreement")
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--names", nargs=2, default=None, metavar=("A", "B"))
    ap.add_argument("--out", type=Path, default=None, help="also write the markdown report here")
    args = ap.parse_args(argv)
    na, nb = args.names or (args.a.stem, args.b.stem)
    text = report(compare(load(args.a), load(args.b)), na, nb)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
