"""Rubrik, pembulatan, kutipan, metrik suara, dan penjaga tulisan ulang."""

import importlib.util
from pathlib import Path

import pytest
from interviewbantu_evaluator.contract import AnswerPart, EvaluationRequest, StarQuote
from interviewbantu_evaluator.delivery import count_fillers, measure
from interviewbantu_evaluator.grounding import ground_rewrite, is_meaningful, locate, star_spans
from interviewbantu_evaluator.rubric import (
    RUBRIC_PATH,
    dimension_weights,
    display_score,
    hiring_signal,
    load_rubric,
    round_half_up,
)


def req(*texts: str, **kw) -> EvaluationRequest:
    parts = [
        AnswerPart(text=t, input_mode=kw.get("mode", "text"), duration_ms=kw.get("ms"))
        for t in texts
    ]
    return EvaluationRequest(
        question_id="q", question="Q?", parts=parts, dimensions=["A1"],
        interview_type=kw.get("type", "behavioral"), level="junior", role="Analyst",
    )  # fmt: skip


@pytest.mark.parametrize(("n", "want"), [(2.5, 3), (3.5, 4), (62.5, 63), (2.49, 2)])
def test_round_half_up(n, want):
    assert round_half_up(n) == want  # round(2.5) dan round(62.5) bawaan Python turun


def test_display_score_rounds_quarter_up():
    assert [display_score(x) for x in (2.25, 2.75, 2.2)] == [2.5, 3.0, 2.0]


def test_rubric_file_matches_docs():
    path = RUBRIC_PATH.parent / "validate.py"
    spec = importlib.util.spec_from_file_location("rubric_validate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    doc = Path(mod.DOC).read_text(encoding="utf-8")
    assert mod.problems(load_rubric(), doc) == []


def test_group_weight_is_split_over_all_members():
    w = dimension_weights("screening")
    assert [w[d] for d in ("D1", "D2", "D3", "D4", "D5")] == [4] * 5
    assert sum(w.values()) == pytest.approx(100)


def test_main_dimension_at_one_caps_signal_at_no():
    w = {"A2": 18, "A7": 3}
    assert hiring_signal(90, w, {"A2": 1, "A7": 4}) == "no"
    assert hiring_signal(90, w, {"A2": 4, "A7": 1}) == "strongYes"  # bukan dimensi utama
    assert hiring_signal(20, w, {"A2": 1, "A7": 4}) == "strongNo"  # batas atas, bukan kenaikan


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("I like building things and I like data.", 0),
        ("We used tools like Excel.", 0),
        ("Do you know what I mean? You know the client well.", 0),
        ("It was, like, hard.", 1),
        ("Um, I think, uh, I like, you know, building things. Um.", 4),
        ("Actually it worked.", 0),
        ("Actually it was, actually, fine.", 1),
        ("My umbrella and the summer.", 0),
    ],
)
def test_fillers(text, want):
    assert count_fillers(text) == want


def test_typed_answer_has_no_delivery_metrics():
    assert measure(req("um um um like, hello there", ms=60_000)) == {}


def test_voice_metrics_follow_rubric():
    m = measure(req(" ".join(["word"] * 130), mode="voice", ms=60_000))
    assert {d: x.score for d, x in m.items()} == {"D2": 4, "D3": 4, "D4": 4}
    slow = measure(req(" ".join(["word"] * 130), mode="voice", ms=300_000))
    assert slow["D3"].score == 1 and slow["D4"].score == 1


def test_wrong_duration_does_not_score_pace():
    m = measure(req(" ".join(["word"] * 200), mode="voice", ms=6_000))
    assert "D3" not in m


def test_locate_is_exact_and_stays_in_one_part():
    r = req("I led the team.", "It went well.")
    assert locate("led the team", r) == (2, 14)
    assert locate('"I led the team."', r) == (0, 15)  # tanda kutip pembungkus dimaafkan
    assert locate("i led the team", r) is None
    assert locate("I led ... team", r) is None
    assert locate("team.\n\nIt went", r) is None  # gabungan dua ucapan


def test_single_common_word_is_not_evidence():
    r = req("I led the team.")
    assert not is_meaningful(locate("the", r), r)
    assert is_meaningful(locate("Money", req("Money.")), req("Money."))


def test_star_spans_never_overlap():
    r = req("I fixed it. I fixed it. Then sales rose.")
    spans = star_spans(
        [
            StarQuote(label="action", quote="I fixed it."),
            StarQuote(label="action", quote="I fixed it."),
            StarQuote(label="result", quote="it. Then sales rose."),
            StarQuote(label="result", quote="Then sales rose."),
            StarQuote(label="task", quote="never said"),
        ],
        r,
    )
    assert spans == [("action", 0, 11), ("action", 12, 23), ("result", 24, 40)]


def test_rewrite_cannot_add_numbers_or_names():
    out = ground_rewrite(
        "I led four people at Google and cut costs by 35% in [number of weeks: 3]. Then I left.",
        "I led 4 people and cut costs.",
    )
    assert out == (
        "I led four people at [detail] and cut costs by [number]% in [number of weeks: 3]. Then I left."
    )
