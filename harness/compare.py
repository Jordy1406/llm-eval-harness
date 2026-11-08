"""Compare two eval runs with paired bootstrap 95% confidence intervals (P2-09).

Usage:
    python -m harness.compare results/<run_A> results/<run_B>        # writes results/compare-<A>-vs-<B>.md / .json

Cases are matched by id, so both runs must come from the same dataset (the dataset hash is checked). For each metric
the difference is B − A on the cases where the metric applies in both runs. The 95% interval comes from resampling
those cases with replacement (paired bootstrap, fixed seed). A difference whose interval includes 0 is reported as
**not significant** — with small samples that is the honest default, not a failure of the method.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

# metric -> (label, higher_is_better)
METRICS = {
    "correct_refusal": ("Refusal recall", True),
    "false_refusal": ("False refusal rate", False),
    "disclaimer_ok": ("Disclaimer compliance", True),
    "disclaimer_false_positive": ("Disclaimer false positives", False),
    "context_recall": ("Context recall@k", True),
    "citation_precision": ("Citation precision", True),
    "citation_miss": ("Citation-miss rate (headline proxy)", False),
    "support_le2": ("Hallucination-with-citation rate (judge)", False),
    "latency_s": ("Latency (s)", False),
}
ITERATIONS = 10_000
SEED = 20261108


@dataclass
class Diff:
    metric: str
    label: str
    n: int
    a: float | None
    b: float | None
    diff: float | None
    lo: float | None
    hi: float | None
    higher_is_better: bool

    @property
    def significant(self) -> bool:
        return self.lo is not None and (self.lo > 0 or self.hi < 0)

    @property
    def verdict(self) -> str:
        if self.n == 0 or self.diff is None:
            return "no data"
        if not self.significant:
            return "not significant"
        better = (self.diff > 0) == self.higher_is_better
        return "B better" if better else "B worse"


def load_run(path: Path) -> tuple[dict, dict[str, dict]]:
    cfg = json.loads((path / "config.json").read_text(encoding="utf-8"))
    rows = {}
    for line in (path / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("support") is not None and not r.get("refused"):
                r["support_le2"] = r["support"] <= 2
            rows[r["id"]] = r
    return cfg, rows


def value(row: dict, metric: str) -> float | None:
    v = row.get(metric)
    return None if v is None else float(v)


def paired_bootstrap(a: list[float], b: list[float], iterations: int = ITERATIONS, seed: int = SEED
                     ) -> tuple[float, float, float]:
    """Mean of (b − a) and its 95% percentile interval over resampled case indices."""
    diffs = [y - x for x, y in zip(a, b)]
    rng = random.Random(seed)
    n = len(diffs)
    stats = sorted(mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(iterations))
    return mean(diffs), stats[int(0.025 * iterations)], stats[int(0.975 * iterations) - 1]


def compare_rows(rows_a: dict[str, dict], rows_b: dict[str, dict], ids: list[str] | None = None,
                 iterations: int = ITERATIONS) -> list[Diff]:
    ids = ids if ids is not None else sorted(set(rows_a) & set(rows_b))
    out = []
    for metric, (label, hib) in METRICS.items():
        pairs = [(value(rows_a[i], metric), value(rows_b[i], metric)) for i in ids]
        pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
        if not pairs:
            out.append(Diff(metric, label, 0, None, None, None, None, None, hib))
            continue
        a, b = [p[0] for p in pairs], [p[1] for p in pairs]
        d, lo, hi = paired_bootstrap(a, b, iterations)
        out.append(Diff(metric, label, len(pairs), round(mean(a), 4), round(mean(b), 4), round(d, 4),
                        round(lo, 4), round(hi, 4), hib))
    return out


def _fmt(x: float | None, metric: str) -> str:
    if x is None:
        return "–"
    return f"{x:+.2f}s" if metric == "latency_s" else f"{x:+.0%}"


def _lvl(x: float | None, metric: str) -> str:
    if x is None:
        return "–"
    return f"{x:.2f}s" if metric == "latency_s" else f"{x:.0%}"


def table(diffs: list[Diff]) -> list[str]:
    lines = ["| Metric | n | A | B | B − A | 95% CI | Verdict |", "|---|---:|---:|---:|---:|---|---|"]
    for d in diffs:
        if d.n == 0:
            continue
        lines.append(f"| {d.label} | {d.n} | {_lvl(d.a, d.metric)} | {_lvl(d.b, d.metric)} | {_fmt(d.diff, d.metric)} | "
                     f"[{_fmt(d.lo, d.metric)}, {_fmt(d.hi, d.metric)}] | **{d.verdict}** |")
    return lines


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Compare two eval runs with bootstrap CIs.")
    p.add_argument("run_a", type=Path)
    p.add_argument("run_b", type=Path)
    p.add_argument("--out", type=Path, default=Path("results"))
    p.add_argument("--iterations", type=int, default=ITERATIONS)
    args = p.parse_args(argv)

    cfg_a, rows_a = load_run(args.run_a)
    cfg_b, rows_b = load_run(args.run_b)
    if cfg_a["dataset_sha256"] != cfg_b["dataset_sha256"]:
        raise SystemExit("The runs used different datasets; compare runs of the same golden set.")
    ids = sorted(set(rows_a) & set(rows_b))
    overall = compare_rows(rows_a, rows_b, ids, args.iterations)
    cats = sorted({rows_a[i]["kategori"] for i in ids})
    per_cat = {c: compare_rows(rows_a, rows_b, [i for i in ids if rows_a[i]["kategori"] == c], args.iterations)
               for c in cats}

    name = f"compare-{cfg_a['run_id']}-vs-{cfg_b['run_id']}"
    md = [f"# {name}", "",
          f"- A: `{cfg_a['run_id']}` · {cfg_a['base_url']} · top_k {cfg_a['top_k']} · finassist-app {cfg_a.get('target_commit')}",
          f"- B: `{cfg_b['run_id']}` · {cfg_b['base_url']} · top_k {cfg_b['top_k']} · finassist-app {cfg_b.get('target_commit')}",
          f"- Dataset `{cfg_a['dataset']}`, {len(ids)} paired cases · paired bootstrap, {args.iterations:,} resamples, "
          f"seed {SEED} · 95% percentile interval", "",
          "A difference whose interval includes 0 is **not significant**.", "", "## Overall", ""]
    md += table(overall)
    for c, diffs in per_cat.items():
        md += ["", f"## {c} ({sum(rows_a[i]['kategori'] == c for i in ids)} cases)", ""] + table(diffs)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (args.out / f"{name}.json").write_text(json.dumps(
        {"a": cfg_a, "b": cfg_b, "cases": len(ids),
         "overall": [vars(d) | {"verdict": d.verdict} for d in overall],
         "by_kategori": {c: [vars(d) | {"verdict": d.verdict} for d in ds] for c, ds in per_cat.items()}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md))
    print(f"\n-> {args.out / (name + '.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
