"""The P2-05 labelling sheet: blind to judge scores, refused answers not scored, cited text included."""

import json

from harness import labelkit


def test_sheet_is_blind_and_skips_refusals(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    rows = [{"id": "G001", "kategori": "definisi", "kesulitan": "mudah", "pertanyaan": "Apa itu waran?",
             "answer": "Waran adalah hak ...", "refused": False, "cited": ["wiki_waran#000"],
             "support": 5, "relevance": 5, "completeness": 4, "judge_reason": "ok"},
            {"id": "G002", "kategori": "harus_menolak", "kesulitan": "mudah", "pertanyaan": "Harga emas?",
             "answer": "Maaf ...", "refused": True, "cited": []}]
    (run / "cases.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"id": "G001", "jawaban_referensi": "Waran adalah hak membeli saham."}) + "\n"
                     + json.dumps({"id": "G002", "jawaban_referensi": ""}), encoding="utf-8")
    out = labelkit.build(run, cases, {"wiki_waran#000": "Waran adalah hak untuk membeli saham ..."})
    a, b = out
    assert a["support"] == a["relevance"] == a["completeness"] == ""          # judge scores are not copied
    assert "judge_reason" not in a and a["jawaban_referensi"] == "Waran adalah hak membeli saham."
    assert a["teks_sumber"].startswith("[wiki_waran#000] Waran adalah hak")
    assert (b["ditolak"], b["support"], b["catatan_label"]) == ("ya", "-", "tidak dinilai: jawaban ditolak")
    assert list(a) == labelkit.COLUMNS


def test_cases_removed_from_the_dataset_are_left_out(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "cases.jsonl").write_text("\n".join(json.dumps({"id": i, "kategori": "definisi", "kesulitan": "mudah",
                                                            "pertanyaan": "q", "answer": "a", "refused": False,
                                                            "cited": []}) for i in ("G001", "G002")), encoding="utf-8")
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"id": "G001", "jawaban_referensi": "r"}), encoding="utf-8")
    assert [r["id"] for r in labelkit.build(run, cases, {})] == ["G001"]
