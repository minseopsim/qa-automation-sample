"""성능 로그 파싱.

가상 로그 한 줄 형식:
    <시각> <종류> <이름> [키=값 ...]
    9:59:59.900 BEGIN search
    10:00:00.350 END search
    10:00:01.000 FPS map value=59.8

시각은 H:MM:SS.mmm 또는 HH:MM:SS.mmm (시 앞자리 0 이 없어도 됨).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import timedelta

_LINE = re.compile(r"^\s*(\d{1,2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?\s+([A-Z]+)\s+(\S+)(.*)$")
_KV = re.compile(r"(\w+)=(\S+)")


@dataclass(frozen=True)
class Event:
    t: timedelta
    kind: str
    name: str
    fields: dict = field(default_factory=dict, compare=False)


def parse_time(h: str, m: str, s: str, frac: str | None) -> timedelta:
    micro = int((frac or "0").ljust(6, "0")[:6])
    return timedelta(hours=int(h), minutes=int(m), seconds=int(s), microseconds=micro)


def parse_lines(lines) -> list[Event]:
    """형식에 맞는 줄만 이벤트로 바꾼다. 나머지 줄(일반 로그)은 무시한다."""
    events = []
    for line in lines:
        m = _LINE.match(line)
        if not m:
            continue
        h, mi, s, frac, kind, name, rest = m.groups()
        events.append(Event(parse_time(h, mi, s, frac), kind, name, dict(_KV.findall(rest))))
    # 문자열이 아니라 시각 값으로 정렬한다 ("9:59" 가 "10:00" 보다 앞)
    return sorted(events, key=lambda e: e.t)


def durations(events: list[Event], name: str) -> list[float]:
    """n번째 BEGIN 과 n번째 END 를 짝지어 걸린 시간(초) 목록. 짝이 없는 남는 쪽은 버린다."""
    begins = [e.t for e in events if e.kind == "BEGIN" and e.name == name]
    ends = [e.t for e in events if e.kind == "END" and e.name == name]
    out = []
    for b, e in zip(begins, ends, strict=False):   # 짝 없는 남는 쪽은 의도적으로 버림
        if e < b:
            raise ValueError(f"{name}: END 가 BEGIN 보다 앞에 있음 ({e} < {b})")
        out.append((e - b).total_seconds())
    return out


def pick(values: list[float], strategy: str = "last") -> float | None:
    """여러 쌍 중 하나 고르기. 측정 절차마다 기준이 달라 선택할 수 있게 한다."""
    if not values:
        return None
    if strategy == "first":
        return values[0]
    if strategy == "last":
        return values[-1]
    if strategy == "max":
        return max(values)
    raise ValueError(f"알 수 없는 strategy: {strategy}")


def fps_stats(events: list[Event], screen: str) -> dict | None:
    """화면별 FPS 최소·평균. 파일 이름과 상관없이 FPS 이벤트가 있으면 계산한다."""
    vals = [float(e.fields["value"]) for e in events
            if e.kind == "FPS" and e.name == screen and "value" in e.fields]
    if not vals:
        return None
    return {"min": min(vals), "avg": round(sum(vals) / len(vals), 1), "samples": len(vals)}


_DIST = re.compile(r"(?<!\d)(\d+)\s*km", re.IGNORECASE)


def distance_km(label: str) -> int | None:
    """'route_150km' -> 150. 숫자 경계를 지켜서 '150km' 를 '50km' 로 읽지 않는다."""
    m = _DIST.search(label)
    return int(m.group(1)) if m else None
