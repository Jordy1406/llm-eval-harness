"""Build the manual-labelling sheet for P2-05 from a run (labels themselves are Jordy's).

    python -m harness.labelkit results/<run_id> [--cases data/golden.jsonl] [--out labels/human_TEMPLATE.csv]

One row per answered case: the question, the reference answer, the system's answer and the text of the chunks it cited,
with empty support / relevance / completeness columns to score 1-5 on the rubric in docs/EVAL_DESIGN.md §5. Refused
answers are listed but not scored. Judge scores are never copied into the sheet, so labelling stays blind (§6).
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT.parent / "finassist-app" / "data" / "index.json"
COLUMNS = ["id", "kategori", "kesulitan", "pertanyaan", "jawaban_referensi", "jawaban_sistem", "ditolak",
           "sumber_dikutip", "teks_sumber", "support", "relevance", "completeness", "catatan_label"]


def chunk_texts(index: Path = INDEX) -> dict[str, str]:
    data = json.loads(index.read_text(encoding="utf-8"))
    return {c["id"]: c["text"] for c in data["chunks"]}


def build(run_dir: Path, cases_file: Path, chunks: dict[str, str], max_chars: int = 2500) -> list[dict]:
    refs = {}
    for line in cases_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            refs[c["id"]] = c.get("jawaban_referensi", "")
    rows = []
    for line in (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["id"] not in refs:          # case removed from the dataset after the run (e.g. dropped in a spot-check)
            continue
        cited = r.get("cited") or []
        text = "\n---\n".join(f"[{cid}] {chunks.get(cid, '(chunk not in index)')}" for cid in cited)
        refused = bool(r.get("refused"))
        rows.append({
            "id": r["id"], "kategori": r["kategori"], "kesulitan": r["kesulitan"], "pertanyaan": r["pertanyaan"],
            "jawaban_referensi": refs.get(r["id"], ""), "jawaban_sistem": r.get("answer", ""),
            "ditolak": "ya" if refused else "tidak", "sumber_dikutip": ", ".join(cited),
            "teks_sumber": text[:max_chars] + ("…" if len(text) > max_chars else ""),
            "support": "-" if refused else "", "relevance": "-" if refused else "",
            "completeness": "-" if refused else "", "catatan_label": "tidak dinilai: jawaban ditolak" if refused else "",
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="harness.labelkit")
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--cases", type=Path, default=ROOT / "data" / "golden.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "labels" / "human_TEMPLATE.csv")
    args = ap.parse_args(argv)
    rows = build(args.run_dir, args.cases, chunk_texts())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:          # BOM: opens cleanly in Excel
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    scored = sum(r["ditolak"] == "tidak" for r in rows)
    print(f"{len(rows)} rows ({scored} to score, {len(rows) - scored} refused) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
