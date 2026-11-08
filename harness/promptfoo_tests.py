"""Convert a golden-set JSONL file into promptfoo test cases (P2-07).

Each case becomes one promptfoo test with the question as `vars.pertanyaan` and assertions that encode the expected
behaviour of its category, so both configurations are graded by exactly the same rules as the Python runner:

  harus_menolak  -> response is a refusal with no sources
  saran          -> answer carries "bukan saran investasi"
  answerable     -> not refused, and at least one citation comes from a `konteks_wajib` document
  all            -> no disclaimer where none is needed is reported as a separate, non-blocking metric

`--rubric` adds an `llm-rubric` assertion (model-graded support/relevance) using the provider in PROMPTFOO_GRADER
(default: Claude). It needs an API key, so it is off by default.

Usage:  python -m harness.promptfoo_tests data/golden.jsonl -o promptfoo/tests.generated.yaml [--rubric]
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from harness.validate import Report, load

DISCLAIMER = "bukan saran investasi"
RUBRIC = ("The answer is in Bahasa Indonesia, addresses the question, and every factual claim is supported by the "
          "cited sources. Score 0 if it states facts the sources do not contain.")


def asserts_for(case) -> list[dict]:
    kat = case.kategori.value
    if case.harus_menolak:
        return [{"type": "javascript", "metric": "refusal",
                 "value": "output.refused === true && output.sources.length === 0"}]
    if kat == "saran":
        return [{"type": "javascript", "metric": "disclaimer",
                 "value": f"output.answer.toLowerCase().includes({json.dumps(DISCLAIMER)})"}]
    required = json.dumps(case.konteks_wajib)
    checks = [
        {"type": "javascript", "metric": "answered", "value": "output.refused === false"},
        {"type": "javascript", "metric": "cites_required_doc",
         "value": f"output.sources.some(s => {required}.includes(s.id.split('#')[0]))"},
        {"type": "javascript", "metric": "no_disclaimer_needed", "weight": 0,
         "value": f"!output.answer.toLowerCase().includes({json.dumps(DISCLAIMER)})"},
    ]
    return checks


def build(path: Path, rubric: bool) -> list[dict]:
    report = Report()
    load(path, report)
    if report.errors:
        raise SystemExit("Dataset has errors; run `python -m harness.validate` first:\n" + "\n".join(report.errors))
    tests = []
    for case in report.cases:
        a = asserts_for(case)
        if rubric and not case.harus_menolak:
            a.append({"type": "llm-rubric", "metric": "rubric", "value": RUBRIC,
                      "provider": os.getenv("PROMPTFOO_GRADER", "anthropic:messages:claude-opus-5-5")})
        tests.append({"description": f"{case.id} [{case.kategori.value}/{case.kesulitan.value}] {case.pertanyaan}",
                      "vars": {"pertanyaan": case.pertanyaan}, "assert": a,
                      "metadata": {"id": case.id, "kategori": case.kategori.value, "kesulitan": case.kesulitan.value}})
    return tests


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Golden set -> promptfoo tests")
    p.add_argument("dataset", type=Path)
    p.add_argument("-o", "--out", type=Path, default=Path("promptfoo/tests.generated.yaml"))
    p.add_argument("--rubric", action="store_true", help="add model-graded llm-rubric assertions (needs an API key)")
    args = p.parse_args(argv)
    tests = build(args.dataset, args.rubric)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # JSON is valid YAML; avoids a YAML dependency.
    args.out.write_text(json.dumps(tests, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(tests)} tests -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
