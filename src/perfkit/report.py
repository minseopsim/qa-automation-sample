"""결과를 CSV 와 Markdown 요약으로."""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Result:
    item: str
    value: str
    criterion: str
    verdict: str
    note: str = ""


def write_csv(results: list[Result], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "value", "criterion", "verdict", "note"])
        w.writeheader()
        for r in results:
            w.writerow(asdict(r))
    return path


def summary_markdown(results: list[Result]) -> str:
    counts = {k: sum(r.verdict == k for r in results) for k in ("PASS", "FAIL", "N/A")}
    lines = [f"PASS {counts['PASS']} / FAIL {counts['FAIL']} / N/A {counts['N/A']}", "",
             "| 항목 | 값 | 기준 | 결과 |", "|---|---|---|---|"]
    lines += [f"| {r.item} | {r.value} | {r.criterion} | {r.verdict} |" for r in results]
    return "\n".join(lines) + "\n"
