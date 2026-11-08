# llm-eval-harness

Evaluation harness for **[FinAssist ID](https://github.com/Jordy1406/finassist-app)**, a Bahasa Indonesia RAG assistant
over public capital-market documents. Goal: measure how often, where and why it fails, and compare configurations with
numbers. Design: **[docs/EVAL_DESIGN.md](docs/EVAL_DESIGN.md)**.

> Status: P2, design done. Headline metric: **hallucination-with-citation rate** (answered cases whose cited source
> does not support the answer). Golden set of 100 hand-written cases across 6 categories, rubric 1-5, judge
> calibrated against 50 human labels.

## Roadmap

- [x] P2-01 Eval design: users, worst failure, categories, distribution, rubric, metrics
- [ ] P2-02 Case format, Pydantic schema and validator
- [ ] P2-03 First 50 cases (hand-written)
- [ ] P2-04 Coverage review + 50 more cases
- [ ] P2-05 50 manual labels
- [ ] P2-06 Runner + RAG metrics
- [ ] P2-07 promptfoo configuration, two configurations
- [ ] P2-08 Judge + calibration (Cohen's kappa)
- [ ] P2-09 Comparison with bootstrap confidence intervals
- [ ] P2-10 Error analysis + report
