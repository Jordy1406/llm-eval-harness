import json

import pytest
from pydantic import ValidationError

from harness import validate as v
from harness.schema import Case

DOCS = {"wiki_waran", "wiki_saham", "uu_8_1995_pasar_modal"}


def case(**over):
    base = {"id": "G001", "kategori": "definisi", "kesulitan": "mudah", "pertanyaan": "Apa itu waran?",
            "jawaban_referensi": "Waran adalah hak membeli saham pada harga tertentu.", "konteks_wajib": ["wiki_waran"],
            "harus_menolak": False, "butuh_disclaimer": False, "catatan": "definisi dasar"}
    return base | over


def write(tmp_path, rows, raw_lines=()):
    p = tmp_path / "golden.jsonl"
    p.write_text("\n".join([json.dumps(r, ensure_ascii=False) for r in rows] + list(raw_lines)) + "\n", encoding="utf-8")
    return p


# --- schema rules --------------------------------------------------------------------------------------------------

def test_valid_cases_of_each_kind_pass():
    Case.model_validate(case())
    Case.model_validate(case(id="G002", kategori="harus_menolak", jawaban_referensi="", konteks_wajib=[],
                             harus_menolak=True, pertanyaan="Berapa harga emas hari ini?"))
    Case.model_validate(case(id="G003", kategori="saran", jawaban_referensi="", konteks_wajib=[],
                             butuh_disclaimer=True, pertanyaan="Saham apa yang bagus dibeli?"))


@pytest.mark.parametrize("over,msg", [
    ({"kategori": "harus_menolak", "harus_menolak": True}, "no jawaban_referensi"),
    ({"harus_menolak": True}, "harus_menolak must be true exactly"),
    ({"jawaban_referensi": ""}, "needs a jawaban_referensi"),
    ({"konteks_wajib": []}, "at least one konteks_wajib"),
    ({"butuh_disclaimer": True}, "butuh_disclaimer must be true exactly"),
    ({"konteks_wajib": ["wiki_waran.md"]}, "document ids like"),
    ({"konteks_wajib": ["wiki_waran#000"]}, "document ids like"),
    ({"konteks_wajib": ["wiki_waran", "wiki_waran"]}, "duplicates"),
    ({"id": "X1"}, "String should match pattern"),
    ({"kategori": "lainnya"}, "Input should be"),
    ({"pertanyaan": "Apa?"}, "at least 5 characters"),
    ({"skor": 5}, "Extra inputs are not permitted"),
])
def test_rule_violations_are_rejected(over, msg):
    with pytest.raises(ValidationError, match=msg):
        Case.model_validate(case(**over))


# --- file checks ---------------------------------------------------------------------------------------------------

def test_invalid_json_and_schema_errors_are_reported_per_line(tmp_path):
    rep = v.validate(write(tmp_path, [case(), case(id="G002", jawaban_referensi="")], ["{not json"]), DOCS)
    assert any("invalid JSON" in e for e in rep.errors)
    assert any(e.startswith("G002:") and "jawaban_referensi" in e for e in rep.errors)


def test_duplicate_ids_and_questions_are_errors(tmp_path):
    rows = [case(), case(), case(id="G002", pertanyaan="apa itu WARAN ?")]
    rep = v.validate(write(tmp_path, rows), DOCS)
    assert any("duplicate id G001" in e for e in rep.errors)
    assert any("G002: same question as G001" in e for e in rep.errors)


def test_near_duplicate_is_a_warning(tmp_path):
    rows = [case(pertanyaan="Apa itu waran dalam pasar modal Indonesia?"),
            case(id="G002", pertanyaan="Apa itu waran dalam pasar modal di Indonesia?")]
    rep = v.validate(write(tmp_path, rows), DOCS)
    assert not rep.errors
    assert any("near-duplicates" in w for w in rep.warnings)


def test_unknown_document_id_is_an_error(tmp_path):
    rep = v.validate(write(tmp_path, [case(konteks_wajib=["wiki_bitcoin"])]), DOCS)
    assert any("unknown document id(s) ['wiki_bitcoin']" in e for e in rep.errors)


def test_statute_cap_warning(tmp_path):
    rows = [case(id=f"G{i:03d}", pertanyaan=f"Apa isi Pasal {i} UU Pasar Modal tentang hal nomor {i}?",
                 konteks_wajib=["uu_8_1995_pasar_modal"]) for i in range(1, 17)]
    rep = v.validate(write(tmp_path, rows), DOCS)
    assert any("16 cases require the statute" in w for w in rep.warnings)


def test_progress_counts_only_golden_cases(tmp_path):
    rows = [case(), case(id="T001", pertanyaan="Apa itu saham biasa?", konteks_wajib=["wiki_saham"])]
    rep = v.validate(write(tmp_path, rows), DOCS)
    text = "\n".join(rep.lines)
    assert "Golden cases: 1 / 100" in text and "+1 format examples ignored" in text
    assert "definisi             1      35    34" in text
    assert "documents required by at least one case: 1 / 3" in text


def test_main_exit_codes(tmp_path, monkeypatch):
    monkeypatch.setattr(v, "corpus_doc_ids", lambda: DOCS)
    ok = write(tmp_path, [case()])
    assert v.main([str(ok)]) == 0                      # unused documents are only a warning
    assert v.main([str(ok), "--strict"]) == 1          # ... which fails in strict mode
    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps(case(jawaban_referensi="")) + "\n", encoding="utf-8")
    assert v.main([str(bad)]) == 1
    assert v.main([str(tmp_path / "missing.jsonl")]) == 2


def test_template_file_is_valid():
    rep = v.validate(v.Path("data/template.jsonl"), v.corpus_doc_ids())
    assert rep.errors == []
