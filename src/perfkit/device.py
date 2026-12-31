"""자동화 대상 장치 인터페이스와 가짜 장치.

실제 장치라면 화면을 받아 글자 인식(OCR)을 하고 좌표를 눌러야 하지만,
시험에서는 FakeDevice 가 화면 상태 기계를 흉내 낸다.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class Device(Protocol):
    def read_text(self) -> list[tuple[str, tuple[int, int]]]: ...
    def tap(self, x: int, y: int) -> None: ...
    def screenshot(self) -> bytes: ...


@dataclass
class Screen:
    texts: dict[str, tuple[int, int]]
    on_tap: dict[str, str] = field(default_factory=dict)   # 누른 글자 -> 다음 화면
    appear_after_reads: int = 0                             # 몇 번 읽은 뒤에 글자가 보이는지 (로딩 흉내)


class FakeDevice:
    def __init__(self, screens: dict[str, Screen], start: str):
        self.screens = screens
        self.current = start
        self._reads = 0
        self.taps: list[tuple[int, int]] = []

    def _go(self, name: str):
        self.current = name
        self._reads = 0

    def read_text(self):
        scr = self.screens[self.current]
        self._reads += 1
        if self._reads <= scr.appear_after_reads:
            return []
        return list(scr.texts.items())

    def tap(self, x, y):
        self.taps.append((x, y))
        scr = self.screens[self.current]
        for text, pos in scr.texts.items():
            if pos == (x, y) and text in scr.on_tap:
                self._go(scr.on_tap[text])
                return

    def screenshot(self) -> bytes:
        return f"SCREEN:{self.current}".encode()
