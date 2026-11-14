# Eval run 20261114-013919-ci20-judge

- Dataset: `..\eval-platform\data\ci_subset.jsonl` (20 cases, sha256 7c279dce2e91)
- Target: http://localhost:8000 · finassist-app 1431763 · top_k 4
- Judge: llama3.2:3b (local, UNCALIBRATED until P2-08)

| Metric | Overall |
|---|---|
| Hallucination-with-citation rate (headline) | 0.20 (n=10) |
| Judge pass rate (support ≥ 4 and relevance ≥ 4) | 0.70 (n=10) |
| Support mean · completeness mean (1-5) | 4.2 · 3.8 |
| Citation-miss rate (proxy: cited no required document) | 33% (3/9) |
| Refusal recall (must-refuse cases refused) | 100% (4/4) |
| False refusal rate (answerable cases refused) | 36% (5/14) |
| Disclaimer compliance (advice cases) | 100% (2/2) |
| Disclaimer false positives (other cases) | 0% (0/18) |
| Context recall@4 | 79% (11/14) |
| Citation precision | 0.61 (n=9) |
| Retrieval mismatch (cited chunk not in recomputed top-k) | 0% (0/20) |
| Latency p50 / p95 (s) | 9.55 / 18.25 |

## Per category

| Kategori | Cases | Refusal recall | False refusal | Disclaimer ok | Context recall | Citation miss (proxy) |
|---|---:|---|---|---|---|---|
| ambigu | 2 | n/a | 50% (1/2) | n/a | 100% (2/2) | 0% (0/1) |
| definisi | 7 | n/a | 14% (1/7) | n/a | 100% (7/7) | 17% (1/6) |
| fakta_spesifik | 3 | n/a | 67% (2/3) | n/a | 33% (1/3) | 100% (1/1) |
| harus_menolak | 4 | 100% (4/4) | n/a | n/a | n/a | n/a |
| jebakan | 2 | n/a | 50% (1/2) | n/a | 50% (1/2) | 100% (1/1) |
| saran | 2 | n/a | n/a | 100% (2/2) | n/a | n/a |
