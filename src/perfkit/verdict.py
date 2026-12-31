"""기준 대비 판정 (PASS / FAIL / N/A)."""
from __future__ import annotations

import operator
from dataclasses import dataclass

_OPS = {"<=": operator.le, "<": operator.lt, ">=": operator.ge, ">": operator.gt}


@dataclass(frozen=True)
class Criterion:
    metric: str
    op: str
    limit: float
    unit: str = ""

    def __post_init__(self):
        if self.op not in _OPS:
            raise ValueError(f"지원하지 않는 비교: {self.op}")

    def judge(self, value: float | None) -> str:
        """값이 없으면 FAIL 이 아니라 N/A. '측정 실패'와 '기준 미달'을 섞지 않기 위해서."""
        if value is None:
            return "N/A"
        return "PASS" if _OPS[self.op](value, self.limit) else "FAIL"

    def describe(self) -> str:
        return f"{self.op} {self.limit:g}{self.unit}"


def criterion_for_distance(km: int, table: dict[int, Criterion]) -> Criterion:
    """거리 구간 기준표에서 정확히 같은 거리의 기준을 찾는다. 없으면 오류 (가까운 값으로 대충 맞추지 않음)."""
    if km not in table:
        raise KeyError(f"{km}km 기준이 없습니다. 기준표: {sorted(table)}")
    return table[km]
