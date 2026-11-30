"""Agreement between score sets (P2-08): kappa values, loading both formats, pass/fail and disagreements."""

import json

from harness import agreement


def test_kappa_known_values():
    assert agreement.kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == 1.0
    assert agreement.kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5], weighted=True) == 1.0
    # one-step disagreements are punished less by the weighted kappa
    a, b = [1, 2, 3, 4, 5, 5], [2, 2, 3, 4, 4, 5]
    assert agreement.kappa(a, b, weighted=True) > agreement.kappa(a, b)
    assert agreement.kappa([], []) is None
    assert agreement.kappa([5, 5, 5], [5, 5, 5]) is None             # no variation: kappa undefined, not 1


def test_loads_label_sheet_and_judge_file_and_compares(tmp_path):
    sheet = tmp_path / "human.csv"
    sheet.write_text("id,support,relevance,completeness,catatan_label\n"
                     "G001,5,5,4,ok\nG002,-,-,-,ditolak\nG003,2,4,2,tidak didukung\nG004,4,4,4,\n", encoding="utf-8-sig")
    judge = tmp_path / "judge.jsonl"
    judge.write_text("\n".join(json.dumps(r) for r in [
        {"id": "G001", "support": 5, "relevance": 5, "completeness": 4, "reason": "fine"},
        {"id": "G003", "support": 5, "relevance": 5, "completeness": 5, "reason": "missed the false premise"},
        {"id": "G004", "support": None, "relevance": None, "completeness": None, "reason": "invalid"},
        {"id": "G009", "support": 4, "relevance": 4, "completeness": 4, "reason": "x"}]), encoding="utf-8")
    human, j = agreement.load(sheet), agreement.load(judge)
    assert set(human) == {"G001", "G003", "G004"} and set(j) == {"G001", "G003", "G009"}
    res = agreement.compare(human, j)
    assert res["n"] == 2 and res["only_a"] == ["G004"] and res["only_b"] == ["G009"]
    assert res["dims"]["support"]["exact"] == 0.5 and res["dims"]["support"]["mae"] == 1.5
    assert res["pass"] == {"agree": 0.5, "kappa": 0.0, "a_pass": 1, "b_pass": 2}
    assert res["largest"][0][0] == "G003"
    text = agreement.report(res, "manusia", "judge")
    assert "| G003 | 2/4/2 | 5/5/5 | missed the false premise |" in text
