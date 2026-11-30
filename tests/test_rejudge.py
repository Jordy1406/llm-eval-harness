"""Rejudging a stored run: only answered, cited cases are graded; verdicts go to their own file."""

import json

from harness import rejudge


class FakeJudge:
    model = "fake:1b"

    def __init__(self):
        self.calls = []

    def grade(self, question, answer, cited_ids, reference):
        self.calls.append((question, cited_ids, reference))
        return None if "broken" in answer else {"support": 2, "relevance": 5, "completeness": 3, "reason": "fake ok",
                                                 "judge_model": self.model}


def test_only_answered_cited_cases_are_graded_and_summary_counts(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    rows = [{"id": "G001", "kategori": "definisi", "pertanyaan": "Q1", "answer": "A1", "refused": False, "cited": ["d#0"]},
            {"id": "G002", "kategori": "harus_menolak", "pertanyaan": "Q2", "answer": "Maaf", "refused": True, "cited": []},
            {"id": "G003", "kategori": "definisi", "pertanyaan": "Q3", "answer": "no sources", "refused": False, "cited": []},
            {"id": "G004", "kategori": "fakta_spesifik", "pertanyaan": "Q4", "answer": "broken", "refused": False,
             "cited": ["d#1"]}]
    (run / "cases.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"id": "G001", "jawaban_referensi": "R1"}) + "\n" + json.dumps({"id": "G004"}),
                     encoding="utf-8")
    judge = FakeJudge()
    verdicts = rejudge.run(run, cases, judge, log=lambda *_: None)
    assert [v["id"] for v in verdicts] == ["G001", "G004"]
    assert judge.calls[0] == ("Q1", ["d#0"], "R1")
    assert verdicts[1]["support"] is None and "no valid JSON" in verdicts[1]["reason"]
    text = rejudge.summary(verdicts, judge.model, run)
    assert "| Answered cases graded | 1 / 2 (invalid JSON: 1) |" in text
    assert "Support ≤ 2 (hallucination-with-citation candidates) | 1: G001 |" in text
    assert rejudge.model_slug("qwen2.5:7b") == "qwen2-5-7b"
