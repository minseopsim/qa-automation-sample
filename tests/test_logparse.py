import pytest

from perfkit.logparse import distance_km, durations, fps_stats, parse_lines, pick

LOG = """\
일반 로그 줄은 무시된다
10:00:00.100 BEGIN search
10:00:00.450 END search
10:00:01.000 BEGIN search
10:00:02.200 END search
10:00:03.000 FPS map value=58.0
10:00:04.000 FPS map value=61.0
10:00:04.500 FPS cluster value=30.5
""".splitlines()


def test_ignores_non_matching_lines():
    assert len(parse_lines(LOG)) == 7


def test_pairs_nth_begin_with_nth_end():
    ev = parse_lines(LOG)
    assert durations(ev, "search") == pytest.approx([0.35, 1.2])


@pytest.mark.parametrize("strategy, expected", [("first", 0.35), ("last", 1.2), ("max", 1.2)])
def test_pick_strategy(strategy, expected):
    assert pick([0.35, 1.2], strategy) == pytest.approx(expected)


def test_pick_empty_is_none():
    assert pick([]) is None


def test_pick_unknown_strategy():
    with pytest.raises(ValueError):
        pick([1.0], "median")


def test_unpaired_extra_begin_is_dropped():
    ev = parse_lines(["1:00:00 BEGIN route", "1:00:02 END route", "1:00:05 BEGIN route"])
    assert durations(ev, "route") == [2.0]


def test_end_before_begin_is_error():
    ev = parse_lines(["1:00:05 END route", "1:00:06 BEGIN route"])
    with pytest.raises(ValueError):
        durations(ev, "route")


# --- 실제로 겪은 버그 유형을 회귀 시험으로 고정 ---

def test_regression_time_sorted_by_value_not_string():
    """문자열 정렬이면 '10:00' 이 '9:59' 보다 앞에 와서 짝이 틀어진다."""
    ev = parse_lines(["10:00:00.200 END search", "9:59:59.900 BEGIN search"])
    assert [e.kind for e in ev] == ["BEGIN", "END"]
    assert durations(ev, "search") == pytest.approx([0.3])


def test_regression_fps_does_not_depend_on_file_name():
    """FPS 는 파일 이름 조건 없이 이벤트만 있으면 계산된다."""
    s = fps_stats(parse_lines(LOG), "map")
    assert s == {"min": 58.0, "avg": 59.5, "samples": 2}


def test_fps_missing_screen_is_none():
    assert fps_stats(parse_lines(LOG), "rear") is None


@pytest.mark.parametrize("label, km", [
    ("route_50km", 50), ("route_150km", 150), ("route_250km", 250), ("long 400 km", 400), ("route", None),
])
def test_regression_distance_boundary(label, km):
    """'150km' 를 '50km' 로 읽던 부분 일치 버그."""
    assert distance_km(label) == km
