"""Validate a golden-set JSONL file and show progress against the design targets.

Usage:
    python -m harness.validate data/golden.jsonl
    python -m harness.validate data/golden.jsonl --strict     # warnings also fail (use before a final eval run)

Errors (exit 1): invalid JSON, schema/rule violations, duplicate ids, duplicate questions, unknown document ids.
Warnings: near-duplicate questions, distribution off target, documents never required, statute over its cap.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from harness.schema import (
    STATUTE_DOC,
    STATUTE_MAX_CASES,
    TARGET_KATEGORI,
    TARGET_KESULITAN,
    TARGET_TOTAL,
    Case,
)

DOCS_DIR = Path(os.getenv("FINASSIST_DOCS", "../finassist-app/docs"))
NEAR_DUP = 0.8


@dataclass
class Report:
    cases: list[Case] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)


def corpus_doc_ids(docs_dir: Path = DOCS_DIR) -> set[str] | None:
    """Document ids of the target corpus: markdown files whose front matter has a `source:` line."""
    if not docs_dir.exists():
        return None
    ids = set()
    for p in docs_dir.glob("*.md"):
        head = p.read_text(encoding="utf-8")[:600]
        if head.startswith("---") and re.search(r"(?m)^source:\s*\S", head):
            ids.add(p.stem)
    return ids


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def _tokens(text: str) -> set[str]:
    return set(_norm(text).split())


def load(path: Path, report: Report) -> None:
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            report.errors.append(f"line {n}: invalid JSON ({exc.msg})")
            continue
        try:
            report.cases.append(Case.model_validate(data))
        except ValidationError as exc:
            where = data.get("id", f"line {n}") if isinstance(data, dict) else f"line {n}"
            for e in exc.errors():
                loc = ".".join(str(x) for x in e["loc"]) or "case"
                report.errors.append(f"{where}: {loc}: {e['msg']}")


def check(report: Report, docs: set[str] | None) -> None:
    cases = report.cases
    for case_id, count in Counter(c.id for c in cases).items():
        if count > 1:
            report.errors.append(f"duplicate id {case_id} ({count}x)")

    seen: dict[str, str] = {}
    for c in cases:
        key = _norm(c.pertanyaan)
        if key in seen:
            report.errors.append(f"{c.id}: same question as {seen[key]}")
        seen.setdefault(key, c.id)
    for i, a in enumerate(cases):
        for b in cases[i + 1:]:
            ta, tb = _tokens(a.pertanyaan), _tokens(b.pertanyaan)
            if _norm(a.pertanyaan) != _norm(b.pertanyaan) and ta and tb and len(ta & tb) / len(ta | tb) >= NEAR_DUP:
                report.warnings.append(f"{a.id} and {b.id} are near-duplicates: {a.pertanyaan!r} / {b.pertanyaan!r}")

    if docs is None:
        report.warnings.append(f"corpus folder {DOCS_DIR} not found: document ids not checked (set FINASSIST_DOCS)")
    else:
        for c in cases:
            unknown = [d for d in c.konteks_wajib if d not in docs]
            if unknown:
                report.errors.append(f"{c.id}: unknown document id(s) {unknown}")


def progress(report: Report, docs: set[str] | None) -> None:
    golden = [c for c in report.cases if c.id.startswith("G")]
    by_cat = Counter(c.kategori.value for c in golden)
    by_diff = Counter(c.kesulitan.value for c in golden)
    out = report.lines
    out.append(f"Golden cases: {len(golden)} / {TARGET_TOTAL}"
               + (f"  (+{len(report.cases) - len(golden)} format examples ignored)" if len(golden) != len(report.cases) else ""))
    out.append("")
    out.append(f"{'kategori':16} {'have':>5} {'target':>7} {'left':>5}")
    for cat, target in TARGET_KATEGORI.items():
        have = by_cat.get(cat, 0)
        out.append(f"{cat:16} {have:5} {target:7} {max(target - have, 0):5}")
        if have > target:
            report.warnings.append(f"kategori {cat}: {have} cases, target {target}")
    out.append("")
    out.append(f"{'kesulitan':16} {'have':>5} {'target':>7} {'left':>5}")
    for diff, target in TARGET_KESULITAN.items():
        have = by_diff.get(diff, 0)
        out.append(f"{diff:16} {have:5} {target:7} {max(target - have, 0):5}")
        if have > target:
            report.warnings.append(f"kesulitan {diff}: {have} cases, target {target}")

    statute = sum(STATUTE_DOC in c.konteks_wajib for c in golden)
    out.append("")
    out.append(f"statute cases: {statute} (max {STATUTE_MAX_CASES})")
    if statute > STATUTE_MAX_CASES:
        report.warnings.append(f"{statute} cases require the statute; design cap is {STATUTE_MAX_CASES} (R05)")
    if docs:
        used = {d for c in golden for d in c.konteks_wajib}
        unused = sorted(docs - used)
        out.append(f"documents required by at least one case: {len(docs & used)} / {len(docs)}")
        if golden and unused:
            report.warnings.append(f"{len(unused)} documents not required by any case yet: {', '.join(unused)}")
    if golden and len(golden) == TARGET_TOTAL:
        for cat, target in TARGET_KATEGORI.items():
            if by_cat.get(cat, 0) != target:
                report.warnings.append(f"final set: kategori {cat} has {by_cat.get(cat, 0)}, design says {target}")


def validate(path: Path, docs: set[str] | None = None) -> Report:
    report = Report()
    load(path, report)
    check(report, docs)
    progress(report, docs)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a golden-set JSONL file.")
    parser.add_argument("path", type=Path)
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)
    if not args.path.exists():
        print(f"File not found: {args.path}", file=sys.stderr)
        return 2
    report = validate(args.path, corpus_doc_ids())
    print("\n".join(report.lines))
    for w in report.warnings:
        print(f"WARNING {w}")
    for e in report.errors:
        print(f"ERROR   {e}")
    failed = bool(report.errors) or (args.strict and bool(report.warnings))
    print(f"\n{'FAILED' if failed else 'OK'}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
