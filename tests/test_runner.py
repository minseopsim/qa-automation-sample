import pytest

from perfkit.runner import Runner, ScenarioError, parse_scenario

OK = """\
name: 검색 후 상세 열기
tap 검색
wait 서울역 timeout=3   # 로딩이 끝날 때까지
tap 서울역
expect 경로 안내
"""


def make(device, clock, tmp_path):
    return Runner(device, tmp_path / "artifacts", clock=clock, sleep=clock.sleep, poll=0.5)


def test_happy_path(search_app, clock, tmp_path):
    r = make(search_app, clock, tmp_path).run(OK)
    assert r.passed and r.name == "검색 후 상세 열기"
    assert search_app.current == "detail"
    assert search_app.taps == [(100, 50), (120, 200)]
    assert not (tmp_path / "artifacts").exists()       # 성공하면 증거 파일을 남기지 않음


def test_wait_uses_fake_clock_not_real_time(search_app, clock, tmp_path):
    make(search_app, clock, tmp_path).run(OK)
    assert 0 < clock.t <= 3                              # 로딩 2번 = 0.5초씩 대기, 실제로는 안 기다림


def test_failure_saves_artifact_and_reason(search_app, clock, tmp_path):
    r = make(search_app, clock, tmp_path).run("tap 검색\nwait 대구역 timeout=2\ntap 서울역\n")
    assert not r.passed
    assert len(r.steps) == 2                             # 실패한 단계에서 멈춤
    fail = r.steps[-1]
    assert fail.artifact.name == "FAIL_step2.png"
    assert fail.artifact.read_bytes() == b"SCREEN:search"
    assert "대구역" in fail.reason and "서울역" in fail.reason   # 무엇을 읽었는지 남김


def test_timeout_is_respected(search_app, clock, tmp_path):
    make(search_app, clock, tmp_path).run("wait 없는글자 timeout=2\n")
    assert 2 <= clock.t < 2.6


def test_expect_does_not_wait(search_app, clock, tmp_path):
    r = make(search_app, clock, tmp_path).run("tap 검색\nexpect 서울역\n")
    assert not r.passed and clock.t == 0                 # 로딩 중이라 즉시 실패


def test_retries_count(search_app, clock, tmp_path):
    r = make(search_app, clock, tmp_path).run("tap 검색\nexpect 서울역 retries=2\n")
    assert r.passed and r.steps[1].attempts == 3         # 3번째 읽기에서 보임


def test_continue_after_fail(search_app, clock, tmp_path):
    r = make(search_app, clock, tmp_path).run("expect 없음\nexpect 설정\n", stop_on_fail=False)
    assert [s.ok for s in r.steps] == [False, True]


@pytest.mark.parametrize("text, msg", [
    ("", "동작이 하나도"), ("jump 검색", "모르는 동작"), ("tap", "대상 글자"), ("wait 검색 timeout=abc", "숫자가 아님"),
])
def test_scenario_validation(text, msg):
    with pytest.raises(ScenarioError, match=msg):
        parse_scenario(text)


def test_comments_and_options_parsed():
    name, steps = parse_scenario("# 주석\nname: x\nwait 경로 안내 timeout=5 retries=1  # 뒤 주석\n")
    assert name == "x"
    assert (steps[0].target, steps[0].timeout, steps[0].retries) == ("경로 안내", 5.0, 1)
