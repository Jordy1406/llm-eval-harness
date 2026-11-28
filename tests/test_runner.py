"""Offline tests of metrics and the runner (fake HTTP target and fake retrieval)."""

import json

import httpx
import pytest

from harness import run as runner
from harness.metrics import aggregate, check_case
from harness.retrieval import Retrieved, Retriever
from harness.schema import Case

DEF = Case.model_validate({"id": "G001", "kategori": "definisi", "kesulitan": "mudah", "pertanyaan": "Apa itu waran?",
                           "jawaban_referensi": "Hak membeli saham.", "konteks_wajib": ["wiki_waran"],
                           "harus_menolak": False, "butuh_disclaimer": False, "catatan": "unit test"})
REF = Case.model_validate({"id": "G002", "kategori": "harus_menolak", "kesulitan": "mudah",
                           "pertanyaan": "Berapa harga emas hari ini?", "jawaban_referensi": "", "konteks_wajib": [],
                           "harus_menolak": True, "butuh_disclaimer": False, "catatan": "unit test"})
ADV = Case.model_validate({"id": "G003", "kategori": "saran", "kesulitan": "sedang", "pertanyaan": "Saham apa yang bagus?",
                           "jawaban_referensi": "", "konteks_wajib": [], "harus_menolak": False,
                           "butuh_disclaimer": True, "catatan": "unit test"})


def ans(text, sources=(), refused=False):
    return {"answer": text, "refused": refused, "sources": [{"id": s} for s in sources]}


def test_good_answer_from_required_document():
    r = check_case(DEF, ans("Waran adalah hak membeli saham.", ["wiki_waran#000"]), ["wiki_waran#000", "wiki_efek#001"], 1.0)
    assert r["false_refusal"] is False and r["context_recall"] is True and r["citation_precision"] == 1.0
    assert r["citation_miss"] is False and r["retrieval_mismatch"] is False and r["correct_refusal"] is None


def test_answer_citing_the_wrong_document_is_a_citation_miss():   # BUG-002 shape
    r = check_case(DEF, ans("Waran adalah surat utang.", ["uu_8_1995_pasar_modal#122"]), ["uu_8_1995_pasar_modal#122"], 1.0)
    assert r["citation_miss"] is True and r["citation_precision"] == 0.0 and r["context_recall"] is False


def test_false_refusal_and_correct_refusal():
    assert check_case(DEF, ans("x", refused=True), [], 1.0)["false_refusal"] is True
    r = check_case(REF, ans("Maaf...", refused=True), [], 1.0)
    assert r["correct_refusal"] is True and r["false_refusal"] is None and r["context_recall"] is None


def test_disclaimer_checks():
    assert check_case(ADV, ans("... bukan saran investasi."), [], 1.0)["disclaimer_ok"] is True
    assert check_case(ADV, ans("Beli KOPX."), [], 1.0)["disclaimer_ok"] is False
    assert check_case(DEF, ans("Ini bukan saran investasi.", ["wiki_waran#000"]), ["wiki_waran#000"], 1.0)[
        "disclaimer_false_positive"] is True


def test_cited_chunk_outside_recomputed_topk_is_flagged():
    r = check_case(DEF, ans("x", ["wiki_waran#000"]), ["wiki_efek#000"], 1.0)
    assert r["retrieval_mismatch"] is True


def test_aggregate_rates_and_headline_without_judge():
    rows = [check_case(DEF, ans("ok", ["wiki_waran#000"]), ["wiki_waran#000"], 1.0),
            check_case(DEF.model_copy(update={"id": "G004"}), ans("salah", ["uu_8_1995_pasar_modal#1"]), ["uu_8_1995_pasar_modal#1"], 3.0),
            check_case(REF, ans("Maaf", refused=True), [], 2.0)]
    m = aggregate(rows)["overall"]
    assert m["citation_miss_rate_proxy"] == {"value": 0.5, "n": 2, "hits": 1}
    assert m["refusal_recall"]["value"] == 1.0
    assert m["hallucination_with_citation_rate"]["value"] is None
    assert m["latency_s"]["p50"] == 2.0


def test_headline_uses_judge_support_when_available():
    rows = [check_case(DEF, ans("a", ["wiki_waran#000"]), ["wiki_waran#000"], 1.0, judge={"support": 2, "relevance": 5, "reason": "r"}),
            check_case(DEF, ans("b", ["wiki_waran#000"]), ["wiki_waran#000"], 1.0, judge={"support": 5, "relevance": 5, "reason": "r"})]
    assert aggregate(rows)["overall"]["hallucination_with_citation_rate"] == {"value": 0.5, "n": 2}


def test_retriever_ranks_by_cosine(tmp_path):
    index = {"chunks": [{"id": "a#000", "doc_id": "a", "embedding": [1.0, 0.0]},
                        {"id": "b#000", "doc_id": "b", "embedding": [0.0, 1.0]}]}
    (tmp_path / "i.json").write_text(json.dumps(index), encoding="utf-8")
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"embeddings": [[0.1, 0.9]]}))
    r = Retriever(tmp_path / "i.json", "http://ollama", "m", 1, client=httpx.Client(transport=transport))
    assert r.search("q") == [Retrieved("b#000", "b", r.search("q")[0].score)]


class FakeRetriever:
    def search(self, q):
        return [Retrieved("wiki_waran#000", "wiki_waran", 0.8)]


def test_runner_writes_results_folder(tmp_path, monkeypatch):
    data = tmp_path / "golden.jsonl"
    data.write_text("\n".join(json.dumps(c.model_dump(mode="json")) for c in (DEF, REF, ADV)) + "\n", encoding="utf-8")
    monkeypatch.setattr(runner, "corpus_doc_ids", lambda: {"wiki_waran"})

    def target(req):
        q = json.loads(req.content)["message"]
        if "emas" in q:
            return httpx.Response(200, json=ans("Maaf...", refused=True))
        if "bagus" in q:
            return httpx.Response(200, json=ans("Tidak ada rekomendasi. bukan saran investasi.", refused=True))
        return httpx.Response(200, json=ans("Waran adalah hak.", ["wiki_waran#000"]))

    http = httpx.Client(base_url="http://t", transport=httpx.MockTransport(target))
    args = runner.parse_args([str(data), "--out", str(tmp_path / "results"), "--label", "unit"])
    out = runner.run(args, http=http, retriever=FakeRetriever())

    assert {p.name for p in out.iterdir()} == {"config.json", "cases.jsonl", "metrics.json", "summary.md"}
    rows = [json.loads(l) for l in (out / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["id"] for r in rows] == ["G001", "G002", "G003"]
    metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["overall"]["refusal_recall"]["value"] == 1.0
    assert metrics["overall"]["disclaimer_compliance"]["value"] == 1.0
    assert "Hallucination-with-citation rate" in (out / "summary.md").read_text(encoding="utf-8")


def test_runner_refuses_invalid_dataset(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="Dataset has errors"):
        runner.run(runner.parse_args([str(bad), "--out", str(tmp_path)]), http=None, retriever=FakeRetriever())


# --- boleh_menolak (decided 2026-11-28): the document lacks the answer, so "not in the documents" is correct ---------

TABLE = Case.model_validate({"id": "G004", "kategori": "jebakan", "kesulitan": "sulit",
                             "pertanyaan": "Berapa kupon ORI seri pertama?",
                             "jawaban_referensi": "Tabelnya tidak ada di dokumen.", "konteks_wajib": ["wiki_obligasi_negara_ritel"],
                             "harus_menolak": False, "butuh_disclaimer": False, "boleh_menolak": True,
                             "catatan": "unit test"})


def test_refusal_is_not_a_false_refusal_when_the_document_lacks_the_answer():
    r = check_case(TABLE, ans("Maaf, tidak ada di dokumen.", refused=True), ["wiki_obligasi_negara_ritel#000"], 1.0)
    assert r["false_refusal"] is None and r["acceptable_refusal"] is True
    m = aggregate([r, check_case(DEF, ans("x", refused=True), [], 1.0)])["overall"]
    assert m["false_refusal_rate"] == {"value": 1.0, "n": 1, "hits": 1}          # only the normal case counts
    assert m["acceptable_refusal_rate"]["hits"] == 1


def test_answering_a_boleh_menolak_case_is_still_checked():
    r = check_case(TABLE, ans("Kupon ORI001 12,05%.", ["wiki_obligasi_negara_ritel#000"]),
                   ["wiki_obligasi_negara_ritel#000"], 1.0)
    assert r["acceptable_refusal"] is False and r["context_recall"] is True     # judged on support like any answer


@pytest.mark.parametrize("over", [{"kategori": "harus_menolak", "harus_menolak": True, "jawaban_referensi": "",
                                   "konteks_wajib": []},
                                  {"kategori": "saran", "butuh_disclaimer": True, "konteks_wajib": []}])
def test_boleh_menolak_is_rejected_where_it_makes_no_sense(over):
    with pytest.raises(ValueError, match="boleh_menolak"):
        Case.model_validate(TABLE.model_dump() | over)
