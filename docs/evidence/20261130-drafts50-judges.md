# Two local judges on 50 draft cases (2026-11-30)

**Status: preparation for P2-08, not a result.** The 50 cases are Claude-drafted cases that Jordy has not reviewed
yet (`data/draft_cases.jsonl`, not the golden set). Neither judge is calibrated: P2-08 decides by agreement with
Jordy's manual labels, which do not exist yet.

Run: `results/20261128-014341-drafts50-baseline` (finassist-app `c02bc82`, llama3.2:3b answering, top_k 4).
Judges graded the 28 answered, cited cases with `python -m harness.rejudge`; agreement with `python -m harness.agreement`.

| | llama3.2:3b | qwen2.5:7b |
|---|---:|---:|
| Pass (support ≥ 4 and relevance ≥ 4) | 22 / 28 | 11 / 28 |
| Support ≤ 2 | 3 (G004, G014, G040) | 10 (G002, G004, G005, G014, G022, G028, G039, G040, G043, G049) |
| Mean support · relevance · completeness | 4.39 · 4.25 · 3.89 | 3.07 · 3.46 · 3.00 |
| Seconds per case (median, RTX 3050 4 GB) | 2.6 | 10.7 |

Agreement between the two judges is low: Cohen's κ 0.24 (support), 0.27 (relevance), 0.21 (completeness); weighted
κ 0.35 / 0.53 / 0.42; pass/fail agree 61 %, κ 0.30. The choice of judge changes the headline numbers, so calibration
against human labels is not optional.

Three spot checks of the largest disagreements (answers read directly, not labels):

| Case | Answer (cited) | 3B | 7B | Reading |
|---|---|---|---|---|
| G002 | "Sukuk adalah Efek Utang …" (cites the statute and the options article, not `wiki_sukuk`) | 5/4/3 | 1/1/1 | wrong definition from the wrong documents: 7B is right |
| G005 | "Perseroan yang telah memperoleh izin usaha dari Bapepam" (no date) | 5/5/5 | 1/2/1 | the question asked for a date: 7B is right |
| G043 | "Indeks Harga Saham Gabungan" (cites the IPO article) | 5/5/5 | 1/3/2 | answer correct, source wrong; 7B's reason ("does not mention…") is itself wrong |

Both judges caught the invented LQ45 list (G040: 1/1/1). Neither recognised the false premise in G050 as such: 3B
gave 5/5/5; 7B failed it on relevance (2) because the answer "does not address why", not because the premise is false.
Full report: `results/…/agreement_3b_vs_7b.md` (results/ is git-ignored).
