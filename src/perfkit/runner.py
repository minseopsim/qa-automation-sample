"""텍스트 시나리오 러너.

시나리오 형식 (한 줄 = 한 동작, '#' 주석):
    name: 검색 시나리오
    tap 검색
    wait 결과 timeout=3
    expect 서울역
    tap 서울역 retries=2

실패하면 그 순간 화면을 artifacts/FAIL_step<N>.png 로 남기고, 읽은 글자를 이유에 적는다.
시계(clock)와 대기(sleep)를 주입받아 시험에서 실제로 기다리지 않는다.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from .device import Device

ACTIONS = {"tap", "wait", "expect"}


@dataclass
class Step:
    no: int
    action: str
    target: str
    timeout: float = 2.0
    retries: int = 0


@dataclass
class StepResult:
    step: Step
    ok: bool
    reason: str = ""
    attempts: int = 1
    artifact: Path | None = None


@dataclass
class RunResult:
    name: str
    steps: list[StepResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.steps) and all(s.ok for s in self.steps)


class ScenarioError(ValueError):
    pass


def parse_scenario(text: str) -> tuple[str, list[Step]]:
    name, steps = "scenario", []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("name:"):
            name = line[5:].strip()
            continue
        parts = line.split()
        action, opts, words = parts[0], {}, []
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                opts[k] = v
            else:
                words.append(p)
        if action not in ACTIONS:
            raise ScenarioError(f"{lineno}번째 줄: 모르는 동작 '{action}'")
        if not words:
            raise ScenarioError(f"{lineno}번째 줄: 대상 글자가 없음")
        try:
            step = Step(len(steps) + 1, action, " ".join(words),
                        timeout=float(opts.get("timeout", 2.0)), retries=int(opts.get("retries", 0)))
        except ValueError as e:
            raise ScenarioError(f"{lineno}번째 줄: 옵션 값이 숫자가 아님 ({e})") from e
        steps.append(step)
    if not steps:
        raise ScenarioError("동작이 하나도 없음")
    return name, steps


class Runner:
    def __init__(self, device: Device, artifacts: Path, clock=time.monotonic, sleep=time.sleep, poll=0.2):
        self.device, self.artifacts = device, Path(artifacts)
        self.clock, self.sleep, self.poll = clock, sleep, poll

    def _find(self, target: str):
        texts = self.device.read_text()
        for text, pos in texts:
            if target in text:
                return pos, texts
        return None, texts

    def _wait_for(self, target: str, timeout: float):
        end = self.clock() + timeout
        while True:
            pos, texts = self._find(target)
            if pos or self.clock() >= end:
                return pos, texts
            self.sleep(self.poll)

    def _do(self, step: Step):
        if step.action == "expect":
            pos, texts = self._find(step.target)
        else:
            pos, texts = self._wait_for(step.target, step.timeout)
        if not pos:
            seen = ", ".join(t for t, _ in texts) or "(글자 없음)"
            return False, f"'{step.target}' 를 못 찾음 (읽은 글자: {seen})"
        if step.action == "tap":
            self.device.tap(*pos)
        return True, ""

    def run(self, scenario_text: str, stop_on_fail: bool = True) -> RunResult:
        name, steps = parse_scenario(scenario_text)
        result = RunResult(name)
        for step in steps:
            ok, reason, attempts = False, "", 0
            while attempts <= step.retries and not ok:
                attempts += 1
                ok, reason = self._do(step)
            sr = StepResult(step, ok, reason, attempts)
            if not ok:
                self.artifacts.mkdir(parents=True, exist_ok=True)
                sr.artifact = self.artifacts / f"FAIL_step{step.no}.png"
                sr.artifact.write_bytes(self.device.screenshot())
            result.steps.append(sr)
            if not ok and stop_on_fail:
                break
        return result
