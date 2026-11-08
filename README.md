# llm-eval-harness

Evaluation harness for **[FinAssist ID](https://github.com/Jordy1406/finassist-app)**, a Bahasa Indonesia RAG assistant
over public capital-market documents. Goal: measure how often, where and why it fails, and compare configurations with
numbers. Design: **[docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md)**.

> Status: P2, design and case format done; golden set not written yet. Headline metric: **hallucination-with-citation rate** (answered cases whose cited source
> does not support the answer). Golden set of 100 hand-written cases across 6 categories, rubric 1-5, judge
> calibrated against 50 human labels.

## Writing golden cases (P2-03)

Cases live in `data/golden.jsonl`, one JSON object per line; `data/template.jsonl` shows the format with three examples
(`T001`-`T003`, ignored by the counts). Fields and rules are in [docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md) §3.

```bash
python -m venv .venv && .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m harness.validate data/golden.jsonl             # errors + progress per category, difficulty, document
python -m harness.validate data/golden.jsonl --strict    # before a final run: warnings fail too
pytest                                                   # 21 tests of the schema and validator
```

The validator rejects: invalid JSON, unknown fields, inconsistent categories (a must-refuse case with a reference
answer, an answerable case without a source, a disclaimer outside `saran`), duplicate ids or questions, and document ids
that are not in FinAssist ID's corpus (`FINASSIST_DOCS`, default `../finassist-app/docs`). It warns on near-duplicate
questions, categories over target, more than 15 statute cases and documents no case requires yet.

## Roadmap

- [x] P2-01 Eval design: users, worst failure, categories, distribution, rubric, metrics
- [x] P2-02 Case format, Pydantic schema and validator (21 tests)
- [ ] P2-03 First 50 cases (hand-written)
- [ ] P2-04 Coverage review + 50 more cases
- [ ] P2-05 50 manual labels
- [ ] P2-06 Runner + RAG metrics
- [ ] P2-07 promptfoo configuration, two configurations
- [ ] P2-08 Judge + calibration (Cohen's kappa)
- [ ] P2-09 Comparison with bootstrap confidence intervals
- [ ] P2-10 Error analysis + report
