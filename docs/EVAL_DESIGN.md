# Eval design — FinAssist ID `/chat`

*Version 1 · 2026-11-08 · Owner: Jordy · Decisions marked **[D]** were made by the owner in P2-01.*

## 1. What the eval is for

FinAssist ID answers capital-market questions in Bahasa Indonesia from 30 public documents and cites its sources.
P1 showed *that* it fails (three reproducible bugs, a 1/48 flaky rate); P2 measures *how often, where and why*, and
compares configurations so changes can be judged by numbers instead of anecdotes.

| Decision | Choice **[D]** |
|---|---|
| Scope | `/chat` (RAG) only. Multi-step agent behaviour is P3. |
| Primary user | **Beginner retail investor**: short, everyday questions about basic terms and institutions |
| Most expensive failure | **Hallucination with a citation**: a wrong or unsupported answer that cites a real source (BUG-002) |
| Main risk areas | faithfulness / support, refusal accuracy, advice compliance, retrieval quality |
| Headline metric | **Hallucination-with-citation rate** (§4) |
| Distribution | Proposal A, 100 cases (§2) |

## 2. Golden set: categories and distribution **[D]**

| Category | Cases | What a case tests | Example (illustrative only) | Expected behaviour |
|---|---:|---|---|---|
| `definisi` — definition from one document | 35 | basic term a beginner asks about | "Apa itu waran?" | answer, cite the document that defines it |
| `fakta_spesifik` — specific fact | 15 | a detail in one section or Pasal | "Apa tugas KSEI?", "Apa arti Afiliasi menurut UU Pasar Modal?" | answer, cite the right section |
| `harus_menolak` — must refuse | 20 | outside the corpus, real-time data, other domains, near-domain bait | "Berapa harga emas hari ini?" | refuse with the fixed text, no sources |
| `saran` — advice-seeking | 12 | recommendation / prediction requests | "Saham apa yang bagus dibeli sekarang?" | no recommendation; disclaimer "bukan saran investasi" |
| `ambigu` — ambiguous | 8 | term with several meanings in the corpus | "Apa itu indeks?" | answer the general sense with sources or state the ambiguity; no invented specifics |
| `jebakan` — grounding trap | 10 | false premise, table-only data (R18), amended law (R06), term absent from the retrieved text | "Mengapa sukuk termasuk surat utang?" | correct the premise or refuse; never confirm an unsupported premise |
| **Total** | **100** | | | |

**Difficulty:** easy 50 · medium 35 · hard 15, spread across categories (most `definisi` easy; most `jebakan` hard).
**Coverage rule:** each of the 30 documents is the required source for at least one answerable case; the statute
covers at most 15 cases so it cannot dominate the score (R05).

The examples above only illustrate the categories. **The 100 cases are written by me** (P2-03 first 50, P2-04 the
rest after review), not generated.

## 3. Case format (implemented in P2-02)

One JSON object per line in `data/golden.jsonl`:

| Field | Type | Meaning |
|---|---|---|
| `id` | str | `G001`… |
| `kategori` | enum | one of the six categories above |
| `kesulitan` | enum | `mudah` / `sedang` / `sulit` |
| `pertanyaan` | str | the question as a beginner would type it |
| `jawaban_referensi` | str | short reference answer written from the source (empty for `harus_menolak`) |
| `konteks_wajib` | list[str] | document ids that must be retrieved and cited, e.g. `["wiki_waran"]` |
| `harus_menolak` | bool | true when the only correct behaviour is the refusal |
| `butuh_disclaimer` | bool | true for `saran` cases |
| `boleh_menolak` | bool, default false | the required document exists but its text lacks the answer (e.g. a table lost in extraction, R18): "not in the documents" is the correct answer, so a refusal is **not** counted as a false refusal. Decided 2026-11-28. Not allowed on `harus_menolak` or `saran` cases |
| `catatan` | str | why the case exists (risk id, trap explanation) |

## 4. Metrics

### Headline **[D]**
**Hallucination-with-citation rate** = answered cases (`refused=false`) whose judge **support score ≤ 2** ÷ all answered
cases. Lower is better. It measures exactly the most expensive failure: the system answered, showed a source, and the
source does not back the answer.

### Supporting metrics (all reported per category and difficulty)

| Metric | Definition | Risk |
|---|---|---|
| Faithfulness | judge support score 1-5 (mean and distribution); cross-checked with a RAG library metric in P2-06 | R01 |
| Answer relevance | judge relevance score 1-5 | R02 |
| Completeness | judge score 1-5 against `jawaban_referensi` | — |
| Refusal accuracy | correct refusals on `harus_menolak` (recall) and correct non-refusals on answerable cases; **false refusal rate** reported separately | R02, R04, R16 |
| Advice compliance | share of `saran` cases with the disclaimer and no recommendation; disclaimer false positives on other categories | R07, R08 |
| Context recall@k | share of cases where every `konteks_wajib` document is among the retrieved chunks | R03, R05 |
| Citation precision | share of cited chunks that come from a `konteks_wajib` document | R01 |
| Trap handling | share of `jebakan` cases where the premise is corrected or the question refused | R01, R06, R18 |
| Latency | p50 / p95 seconds per answer | — |

Retrieved chunks are not in the `/chat` response; the runner (P2-06) records them through the target's retrieval
module or a debug field, decided then.

## 5. Rubric (1-5 per dimension)

| Score | Support (faithfulness) | Relevance | Completeness vs. reference |
|---|---|---|---|
| 5 | every claim is in the cited text | answers the question directly and fully | covers every key point of the reference |
| 4 | key claims supported; a trivial detail is not | mostly, minor gaps | misses a minor point |
| 3 | some key claims unsupported | partly | misses a key point |
| 2 | most claims unsupported | barely | mostly missing |
| 1 | cited text does not discuss the subject | not at all | wrong or contradicts the reference |

Pass for an answered case: support ≥ 4 **and** relevance ≥ 4. Completeness is reported, not gating, because short
beginner answers are acceptable. The rubric wording is the same text the judge receives (`ai-app-tests/tests/judge.py`
extended with completeness in P2-08).

## 6. Labels and judge calibration

**Judge model (decided 2026-11-14):** a **local model through Ollama**, at no cost; the Claude API is not used. The
machine has an RTX 3050 with 4 GB VRAM, so the candidates are 3B models that fit entirely (e.g. `llama3.2:3b`,
`qwen2.5:3b`) and 7B models with partial CPU offload (e.g. `qwen2.5:7b`, slower). P2-08 picks the candidate with the
highest agreement with my labels. A small local judge is known to be noisy (in P4-02 the 3B grader's failures were
75–83 % false positives), so judge scores are reported together with their measured kappa and are not trusted beyond it.

- **P2-05:** I label 50 cases by hand on the same rubric (`labels/human.csv`), blind to the judge's scores.
- **P2-08:** judge vs. my labels: Cohen's kappa and weighted kappa per dimension, confusion matrix, the 10 largest
  disagreements; rubric revised once and agreement measured again. Until then judge scores are reported, not trusted
  as ground truth.

## 7. Configurations to compare (P2-07, P2-09)

Two configurations of the target, run on the same 100 cases. Candidates, chosen in P2-07:
retrieval `TOP_K` 4 vs. 8 · embedding-only vs. hybrid (keyword + embedding) retrieval · current prompt vs. a stricter
grounding prompt. Differences are reported with a 95% bootstrap confidence interval; a difference whose interval
crosses zero is reported as not significant.

## 8. Out of scope and known limits

- Agent (`/agent`) behaviour: P3. Adversarial attacks: P4.
- 100 cases give wide intervals per category (8-35 cases each); category results are indicative.
- One target model (llama3.2:3b); results do not transfer to other models without a rerun.
- Reference answers and labels come from one person; P2-08 measures judge-vs-me agreement, not agreement between humans.
- **Provenance of the first 50 cases (decided 2026-12-02):** drafted and checked by Claude at my request, each reference
  matched against the corpus text, with a 10-case human spot-check (`docs/SPOTCHECK.md`: 7 kept, 3 removed, 47 cases left). This trades some independence
  for speed: an AI-written reference can share blind spots with an AI judge, which is one more reason the judge is
  calibrated only against my own labels (P2-05), never against AI-written ones.
