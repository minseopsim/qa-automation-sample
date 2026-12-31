import csv

import pytest

from perfkit.cli import analyze, main
from perfkit.report import Result, summary_markdown, write_csv
from perfkit.verdict import Criterion, criterion_for_distance


@pytest.mark.parametrize("op, limit, value, expected", [
    ("<=", 1.5, 1.5, "PASS"), ("<=", 1.5, 1.51, "FAIL"),
    ("<", 1.5, 1.5, "FAIL"), (">", 25, 25.1, "PASS"), (">", 25, 25, "FAIL"), (">=", 25, 25, "PASS"),
])
def test_judge_boundaries(op, limit, value, expected):
    assert Criterion("m", op, limit).judge(value) == expected


def test_missing_value_is_na_not_fail():
    assert Criterion("m", "<=", 1).judge(None) == "N/A"


def test_unknown_operator_rejected():
    with pytest.raises(ValueError):
        Criterion("m", "==", 1)


def test_distance_table_exact_match_only():
    table = {50: Criterion("r50", "<=", 3), 200: Criterion("r200", "<=", 3), 400: Criterion("r400", "<=", 3)}
    assert criterion_for_distance(200, table).metric == "r200"
    with pytest.raises(KeyError):
        criterion_for_distance(150, table)


def test_csv_roundtrip(tmp_path):
    rows = [Result("search", "0.300s", "<= 1.5s", "PASS"), Result("route", "-", "<= 3s", "N/A", "값 없음")]
    p = write_csv(rows, tmp_path / "out" / "summary.csv")
    with p.open(encoding="utf-8-sig") as f:
        got = list(csv.DictReader(f))
    assert [r["verdict"] for r in got] == ["PASS", "N/A"]
    assert got[1]["note"] == "값 없음"


def test_summary_counts():
    md = summary_markdown([Result("a", "1", "x", "PASS"), Result("b", "2", "x", "FAIL"), Result("c", "-", "x", "N/A")])
    assert md.startswith("PASS 1 / FAIL 1 / N/A 1")


def test_analyze_end_to_end():
    lines = ["0:00:00 BEGIN search", "0:00:00.400 END search", "0:00:01 FPS map value=24"]
    res = {r.item: r for r in analyze(lines)}
    assert res["search"].verdict == "PASS"
    assert res["route"].verdict == "N/A"
    assert res["fps:map"].verdict == "FAIL"


def test_cli_exit_codes(tmp_path, capsys):
    log = tmp_path / "a.log"
    log.write_text("0:00:00 BEGIN search\n0:00:00.4 END search\n0:00:01 BEGIN route\n0:00:02 END route\n",
                   encoding="utf-8")
    assert main([str(log), "--out", str(tmp_path / "o")]) == 0
    assert (tmp_path / "o" / "summary.csv").is_file()
    assert main([str(tmp_path / "missing.log")]) == 2
    capsys.readouterr()
