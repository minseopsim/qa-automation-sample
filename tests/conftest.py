import pytest

from perfkit.device import FakeDevice, Screen


class FakeClock:
    """시험에서 실제로 기다리지 않도록 시간을 직접 움직인다."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def search_app():
    """홈 -> 검색 -> (로딩 2번 뒤) 결과 목록 -> 상세 로 이어지는 가짜 앱."""
    return FakeDevice({
        "home": Screen({"검색": (100, 50), "설정": (300, 50)}, on_tap={"검색": "search"}),
        "search": Screen({"결과": (10, 10), "서울역": (120, 200), "부산역": (120, 260)},
                         on_tap={"서울역": "detail"}, appear_after_reads=2),
        "detail": Screen({"서울역 상세": (50, 50), "경로 안내": (200, 400)}),
    }, start="home")
