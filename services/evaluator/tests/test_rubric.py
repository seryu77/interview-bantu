import pytest

from interviewbantu_evaluator.rubric import load_rubric, session_score


def test_all_fours_is_100():
    w = {"A1": 50, "A2": 50}
    assert session_score(w, {"A1": 4, "A2": 4}) == pytest.approx(100)


def test_all_ones_is_0():
    w = {"A1": 50, "A2": 50}
    assert session_score(w, {"A1": 1, "A2": 1}) == pytest.approx(0)


def test_na_is_dropped_and_renormalized():
    w = {"A1": 50, "A2": 50}
    assert session_score(w, {"A1": 4, "A2": None}) == pytest.approx(100)


def test_rubric_weights_sum_to_100():
    rubric = load_rubric()
    for itype, weights in rubric["weights"].items():
        assert sum(weights.values()) == 100, itype
