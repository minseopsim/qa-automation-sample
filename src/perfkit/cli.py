"""명령줄: 로그 파일 하나를 분석해 CSV 와 요약을 만든다.

    python -m perfkit.cli examples/sample.log --out out
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .logparse import durations, fps_stats, parse_lines, pick
from .report import Result, summary_markdown, write_csv
from .verdict import Criterion

DEFAULT = {
    "search": Criterion("search", "<=", 1.5, "s"),
    "route": Criterion("route", "<=", 3.0, "s"),
}
FPS_MIN = Criterion("fps_min", ">", 25)


def analyze(lines, criteria=DEFAULT) -> list[Result]:
    ev = parse_lines(lines)
    out = []
    for name, crit in criteria.items():
        vals = durations(ev, name)
        v = pick(vals, "last")
        note = f"쌍 {len(vals)}개 중 마지막" if len(vals) > 1 else ""
        out.append(Result(name, "-" if v is None else f"{v:.3f}s", crit.describe(), crit.judge(v), note))
    for screen in sorted({e.name for e in ev if e.kind == "FPS"}):
        s = fps_stats(ev, screen)
        out.append(Result(f"fps:{screen}", f"min {s['min']} / avg {s['avg']}", FPS_MIN.describe(),
                          FPS_MIN.judge(s["min"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="perfkit")
    ap.add_argument("log", type=Path)
    ap.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args(argv)
    if not a.log.is_file():
        print(f"로그 파일이 없습니다: {a.log}", file=sys.stderr)
        return 2
    results = analyze(a.log.read_text(encoding="utf-8").splitlines())
    write_csv(results, a.out / "summary.csv")
    md = summary_markdown(results)
    (a.out / "summary.md").write_text(md, encoding="utf-8")
    print(md)
    return 0 if all(r.verdict == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
