# llm-eval-harness

Evaluation harness for **[FinAssist ID](https://github.com/Jordy1406/finassist-app)**, a Bahasa Indonesia RAG assistant
over public capital-market documents. Goal: measure how often, where and why it fails, and compare configurations with
numbers. Design: **[docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md)**.

> Status: P2, design, case format and runner done; golden set not written yet. Headline metric: **hallucination-with-citation rate** (answered cases whose cited source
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

## Running an eval (P2-06)

```bash
cd ../finassist-app && docker compose up -d && cd -        # target on :8000, Ollama on the host
python -m harness.run data/golden.jsonl --label baseline   # -> results/<run_id>/
```

Each run validates the dataset first, then writes to `results/<run_id>/` (git-ignored):

| File | Contents |
|---|---|
| `config.json` | dataset path and sha256, target URL and finassist-app commit, index, embedding model, top-k, timestamps |
| `cases.jsonl` | one row per case: answer, refusal, cited chunks, recomputed top-k, every check, latency |
| `metrics.json` | all metrics overall, per category and per difficulty |
| `summary.md` | the table below |

| Metric | How it is computed |
|---|---|
| **Hallucination-with-citation rate** (headline) | answered cases with judge support ≤ 2; needs the judge (`--judge`, P2-08) |
| Citation-miss rate (proxy) | answered cases whose citations include no `konteks_wajib` document — the BUG-002 shape, measurable without a judge |
| Refusal recall / false refusal rate | must-refuse cases refused / answerable cases refused |
| Disclaimer compliance / false positives | advice cases with "bukan saran investasi" / other cases with it |
| Context recall@k | every `konteks_wajib` document is in the top-k |
| Citation precision | share of cited chunks from a `konteks_wajib` document |
| Retrieval mismatch | a cited chunk missing from the recomputed top-k (shows drift between the harness and the target) |
| Latency p50 / p95 | wall-clock seconds per `/chat` call |

**Retrieved chunks.** `/chat` returns only the chunks it cites. The harness recomputes the target's top-k with the same
index, embedding model and k, without changing the system under test; the mismatch rate checks that assumption
(0 / 3 on the smoke run).

**Ragas or DeepEval?** Both compute faithfulness and answer relevancy with an LLM judge (OpenAI by default) and add a
heavy dependency. Until the Claude API key is configured, the harness computes every deterministic metric itself and
reports the headline as "n/a" next to a labelled proxy. The library choice is made when the judge runs (P2-06b/P2-08),
comparing it against the existing rubric judge from `ai-app-tests`.

Smoke run on the three format examples (2026-11-08, finassist-app `c7a20e0`): refusal recall 1/1, false refusal 0/1,
disclaimer compliance 1/1, context recall 1/1, citation precision 1.00, retrieval mismatch 0/3.

## Roadmap

- [x] P2-01 Eval design: users, worst failure, categories, distribution, rubric, metrics
- [x] P2-02 Case format, Pydantic schema and validator (21 tests)
- [ ] P2-03 First 50 cases (hand-written)
- [ ] P2-04 Coverage review + 50 more cases
- [ ] P2-05 50 manual labels
- [x] P2-06 Runner + deterministic RAG and business metrics (judge-based metrics pending the API key)
- [ ] P2-07 promptfoo configuration, two configurations
- [ ] P2-08 Judge + calibration (Cohen's kappa)
- [ ] P2-09 Comparison with bootstrap confidence intervals
- [ ] P2-10 Error analysis + report
