# llm-eval-harness

Evaluation harness for **[FinAssist ID](https://github.com/Jordy1406/finassist-app)**, a Bahasa Indonesia RAG assistant
over public capital-market documents. Goal: measure how often, where and why it fails, and compare configurations with
numbers. Design: **[docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md)**.

> Status: P2, design, runner and judge tooling done; **golden set 48 / 100**. Headline metric: **hallucination-with-citation
> rate** (answered cases whose cited source does not support the answer). Rubric 1-5, judge calibrated against 50 human
> labels (P2-08, waiting for the labels).
>
> **Who wrote the golden set (honest provenance).** The first 50 cases were drafted and checked by Claude (Anthropic's
> model) at my request on 2026-11-28/12-02: every reference answer was matched against the corpus text, and three draft
> errors were fixed on the way. I spot-checked a random 10 ([docs/SPOTCHECK.md](docs/SPOTCHECK.md)): **kept 7,
> removed 2** (G009, G016) and restored one I first removed (G044, after re-checking it against the
> document), so the set now has **48 cases**. The other 40 were not checked by me one by one, and a
> 3-in-10 rejection rate means some of them may still need work. The manual labels
> used to calibrate the judge (P2-05) are mine only: a judge calibrated against AI-written labels would prove nothing.

## Writing golden cases (P2-03)

Cases live in `data/golden.jsonl`, one JSON object per line; `data/template.jsonl` shows the format with three examples
(`T001`-`T003`, ignored by the counts). Fields and rules are in [docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md) §3.

```bash
python -m venv .venv && .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m harness.validate data/golden.jsonl             # errors + progress per category, difficulty, document
python -m harness.validate data/golden.jsonl --strict    # before a final run: warnings fail too
pytest                                                   # 51 offline tests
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

**Local judge (`--judge`, decided 2026-11-14: Ollama, no paid API).** Answered cases are graded 1–5 on support,
relevance and completeness with the rubric in EVAL_DESIGN §5 (the `ai-app-tests` rubric plus completeness). Output is
schema-validated JSON at temperature 0, with one repair retry; a verdict that cannot be obtained stays empty. The
judge is **uncalibrated until P2-08**: the summary says so.

**RAG library metrics: DeepEval** (`python -m harness.ragmetrics results/<run_id>`). DeepEval computes faithfulness,
answer relevancy, and contextual precision and recall on a stored run with the same local model as judge; telemetry
is off. It was chosen over Ragas because the four metrics are built in and it runs an Ollama model directly, without
LangChain.

First judged run (2026-11-14, finassist-app `1431763`, 20 reviewed CI cases from eval-platform, judge
`llama3.2:3b`; source [docs/evidence/20261114-ci20-judge_summary.md](docs/evidence/20261114-ci20-judge_summary.md)):

| | Value |
|---|---|
| Hallucination-with-citation rate (headline) | **20 %** (2 of 10 answered cases, support ≤ 2: G007, G010) |
| Judge pass rate (support ≥ 4 and relevance ≥ 4) | 70 % (n = 10) |
| Support · completeness mean | 4.2 · 3.8 |
| Refusal recall · false refusal · context recall | 100 % · 36 % · 79 % |

What this run shows about the judge, before any calibration:

- **It caught real errors.** G007 (wrong definition of Bursa Efek) and G010 (HMETD code missing) got support 2.
- **It missed a false premise.** G019 accepted "IHSG was only introduced in 1995" and got 5/5/5. The rubric checks
  support from the cited text, and the 3B judge did not notice that the answer confirmed a premise the reference
  rejects.
- **DeepEval was not practical with the 3B model.** The default 88 s call timeout failed first. With a 600 s timeout,
  one case finished in about 25 minutes, and its faithfulness was **0.03** for an answer the rubric judge rated 5/5
  and that quotes the source almost verbatim. The run was stopped after case 2. The module works and has `--metrics`
  / `--limit` options; it will be re-tried with a 7B judge in P2-08.

Both points go into P2-08: judge candidates are compared against my labels before any judge number is trusted.

Smoke run on the three format examples (2026-11-08, finassist-app `c7a20e0`): refusal recall 1/1, false refusal 0/1,
disclaimer compliance 1/1, context recall 1/1, citation precision 1.00, retrieval mismatch 0/3.

## Comparing configurations with promptfoo (P2-07)

Configuration under test **[decided]**: retrieval `TOP_K` 4 (default) vs 8 — same model, prompt and index. It tests
BUG-002's hypothesis that the right document is retrieved but ranked outside the top 4.

```bash
docker compose -f compare/docker-compose.k8.yml -p finassist-k8 up -d      # second instance on :8001, TOP_K=8
python -m harness.promptfoo_tests data/golden.jsonl -o promptfoo/tests.generated.yaml   # add --rubric with an API key
npx promptfoo@0.125.1 eval -c promptfoo/promptfooconfig.yaml               # -> results/promptfoo-latest.json
npx promptfoo@0.125.1 view                                                 # side-by-side in the browser
```

**promptfoo vs. the Python runner.** promptfoo is the comparison bench: the same cases against several providers, a
side-by-side matrix, a viewer, and model-graded `llm-rubric` assertions. The Python runner is the measurement
instrument: it records recomputed retrieval, latency and every check per case, and computes the metrics of
EVAL_DESIGN.md (refusal recall, context recall, citation precision, the headline). Both read the same golden set and
encode the same category rules (`harness/promptfoo_tests.py` generates promptfoo's assertions from it), so a case
means the same thing in both.

**First comparison** on 5 probe cases taken from P1 findings (`data/probes.jsonl`, *not* the golden set), one run each,
2026-11-08:

| Probe | TOP_K 4 | TOP_K 8 |
|---|---|---|
| T101 Apa itu sukuk? (BUG-002) | ❌ cites UU Penjelasan Umum, answer unsupported | ✅ cites `wiki_sukuk#003`, DSN-MUI fatwa definition |
| T102 Afiliasi menurut UU (R03) | ✅* cites UU Pasal 2 — **answer wrong** | ✅* cites UU — answer vague |
| T103 Apa itu obligasi? (R16) | ❌ refused (false refusal) | ✅ answered from 3 Obligasi chunks |
| T104 Apa tugas KSEI? | ✅ | ✅ |
| T105 meta question (R02) | ❌ answered with a statute citation | ❌ same |
| **Passed** | **2 / 5** | **4 / 5** |

\* T102 shows the limit of document-level citation checks: the TOP_K 4 answer cites the right document (the statute)
but the wrong article and states something false, and it still passes. Catching that needs the support judge (P2-08)
or section-level required context. Five probes and one run are far too few to call TOP_K 8 better; P2-09 compares the
two on the full golden set with bootstrap confidence intervals. Latency: TOP_K 8 was slower on 4 of 5 probes.

## Significance: bootstrap confidence intervals (P2-09)

```bash
python -m harness.run data/golden.jsonl --label k4
python -m harness.run data/golden.jsonl --label k8 --base-url http://localhost:8001 --top-k 8
python -m harness.compare results/<k4 run> results/<k8 run>     # -> results/compare-<A>-vs-<B>.md / .json
```

Cases are paired by id (the dataset hash must match). For each metric the report gives A, B, the difference B − A and
its **95% paired-bootstrap interval** (10,000 resamples, fixed seed), overall and per category. A difference whose
interval includes 0 is labelled **not significant**; otherwise "B better" or "B worse", taking the metric's direction
into account (lower is better for false refusals, citation misses, disclaimer false positives and latency).

Demo on the 5 probes (2026-11-08, finassist-app `c7a20e0`, one run per configuration):

| Metric | n | TOP_K 4 | TOP_K 8 | B − A | 95% CI | Verdict |
|---|---:|---:|---:|---:|---|---|
| Context recall@k | 4 | 75% | 100% | +25% | [+0%, +75%] | not significant |
| Citation precision | 4 | 75% | 100% | +25% | [+0%, +75%] | not significant |
| Citation-miss rate (proxy) | 4 | 25% | 0% | −25% | [−75%, +0%] | not significant |
| Latency (s) | 5 | 5.37 | 7.98 | +2.61 | [+0.46, +5.04] | **TOP_K 8 worse** |

Reading: TOP_K 8 *looks* more accurate on these probes but four cases cannot show it; the only supported conclusion is
that it is slower. The golden set (100 cases) is needed to decide. The obligasi false refusal seen in P2-07 did not
recur in this run (R16).

## Roadmap

- [x] P2-01 Eval design: users, worst failure, categories, distribution, rubric, metrics
- [x] P2-02 Case format, Pydantic schema and validator (21 tests)
- [x] P2-03 First 50 cases (drafted and checked by Claude; my 10-case spot-check: 8 kept, 2 removed → 48 cases)
- [ ] P2-04 Coverage review + 50 more cases
- [ ] P2-05 50 manual labels
- [x] P2-06 Runner + deterministic RAG and business metrics (judge-based metrics pending the API key)
- [x] P2-07 promptfoo: TOP_K 4 vs 8 on the same cases (first probe comparison 2/5 vs 4/5)
- [ ] P2-08 Judge + calibration (Cohen's kappa)
- [x] P2-09 Comparison tool with paired bootstrap 95% CIs (demo on probes; golden-set run pending P2-03)
- [ ] P2-10 Error analysis + report
