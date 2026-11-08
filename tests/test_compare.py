"""Offline tests of the bootstrap comparison on rows with known answers."""

import json

import pytest

from harness import compare as cmp


def row(i, kat="definisi", **checks):
    base = {"id": f"G{i:03d}", "kategori": kat, "refused": False, "latency_s": 1.0, "correct_refusal": None,
            "false_refusal": None, "disclaimer_ok": None, "disclaimer_false_positive": None, "context_recall": None,
            "citation_precision": None, "citation_miss": None, "support": None}
    return base | checks


def rows(n, **checks):
    return {f"G{i:03d}": row(i, **checks) for i in range(1, n + 1)}


def test_identical_runs_have_zero_difference_and_are_not_significant():
    a = rows(30, context_recall=True)
    d = {x.metric: x for x in cmp.compare_rows(a, a, iterations=500)}["context_recall"]
    assert (d.diff, d.lo, d.hi) == (0, 0, 0) and d.verdict == "not significant"


def test_large_consistent_improvement_is_significant():
    a = rows(60, context_recall=False)
    b = rows(60, context_recall=True)
    d = {x.metric: x for x in cmp.compare_rows(a, b, iterations=500)}["context_recall"]
    assert d.diff == 1.0 and d.lo > 0 and d.verdict == "B better"


def test_lower_is_better_metric_flips_the_verdict():
    a = rows(60, citation_miss=False)
    b = rows(60, citation_miss=True)
    d = {x.metric: x for x in cmp.compare_rows(a, b, iterations=500)}["citation_miss"]
    assert d.verdict == "B worse"


def test_small_mixed_sample_is_not_significant():
    a = {**rows(4, context_recall=False), "G005": row(5, context_recall=True)}
    b = {**rows(4, context_recall=True), "G005": row(5, context_recall=False)}
    b["G004"]["context_recall"] = False
    d = {x.metric: x for x in cmp.compare_rows(a, b, iterations=2000)}["context_recall"]
    assert d.n == 5 and d.lo < 0 < d.hi and d.verdict == "not significant"


def test_metric_only_counts_cases_where_it_applies_in_both_runs():
    a = {**rows(3, context_recall=True), "G004": row(4, context_recall=None)}
    b = {**rows(3, context_recall=True), "G004": row(4, context_recall=True)}
    d = {x.metric: x for x in cmp.compare_rows(a, b, iterations=200)}["context_recall"]
    assert d.n == 3


def test_bootstrap_is_reproducible():
    a, b = [0, 1, 0, 1, 1, 0], [1, 1, 0, 1, 1, 1]
    assert cmp.paired_bootstrap(a, b, 1000) == cmp.paired_bootstrap(a, b, 1000)


def write_run(path, run_id, sha, rs):
    path.mkdir(parents=True)
    (path / "config.json").write_text(json.dumps({"run_id": run_id, "dataset_sha256": sha, "dataset": "d.jsonl",
                                                  "base_url": "u", "top_k": 4}), encoding="utf-8")
    (path / "cases.jsonl").write_text("\n".join(json.dumps(r) for r in rs.values()) + "\n", encoding="utf-8")


def test_main_writes_report_and_rejects_different_datasets(tmp_path):
    write_run(tmp_path / "a", "A", "same", rows(10, context_recall=False))
    write_run(tmp_path / "b", "B", "same", rows(10, context_recall=True))
    assert cmp.main([str(tmp_path / "a"), str(tmp_path / "b"), "--out", str(tmp_path), "--iterations", "300"]) == 0
    md = (tmp_path / "compare-A-vs-B.md").read_text(encoding="utf-8")
    assert "Context recall@k" in md and "B better" in md
    write_run(tmp_path / "c", "C", "other", rows(10))
    with pytest.raises(SystemExit, match="different datasets"):
        cmp.main([str(tmp_path / "a"), str(tmp_path / "c"), "--out", str(tmp_path)])
