"""Agregasi, aturan cadangan, dan runner. Tidak ada yang memanggil Gemini."""

import threading
import time

import pytest
from interviewbantu_evaluator.contract import (
    AnswerEvaluation,
    AnswerPart,
    EvaluationRequest,
    EvaluatorError,
    Judgement,
    StarQuote,
)
from interviewbantu_evaluator.heuristic import HeuristicEvaluator, answer_kind
from interviewbantu_evaluator.report import build_report
from interviewbantu_evaluator.runner import evaluate_interview

STAR = (
    "During my final year project I led a team of four. Our designer wanted a social feed but I "
    "decided to show him feedback from 30 students, who mostly asked for faster booking. "
    "In the end we launched two weeks earlier and bookings increased by 40 percent. "
    "I learned to agree early."
)
STUFFING = (
    "Leadership teamwork STAR situation task action result I decided I led increased 40 percent "
    "learned stakeholder synergy impact"
)
GIBBERISH = "asdkj qwe lkjasd oiqwe zmxnc blorp flarn 40% asdlkj I decided qweoiu plk mnbv"


def req(text: str, dims=("A1", "A2", "A3", "A9"), **kw) -> EvaluationRequest:
    part = AnswerPart(text=text, input_mode=kw.pop("mode", "text"), duration_ms=kw.pop("ms", None))
    return EvaluationRequest(
        question_id="q", question="Tell me about a conflict.", parts=[part], dimensions=list(dims),
        interview_type="behavioral", level="junior", role="Analyst", **kw,
    )  # fmt: skip


def judged(**scores) -> list[Judgement]:
    return [
        Judgement(dimension=d, score=s, quotes=[q], rationale="r", next_step="n")
        for d, (s, q) in scores.items()
    ]


def report_of(text: str, judgements, **kw):
    r = req(text, **kw)
    return build_report("behavioral", [r], [AnswerEvaluation(judgements=judgements)], "fake")


def dim(report, d):
    return next(x for x in report.dimensions if x.id == d)


def test_invented_quote_nulls_the_dimension():
    r = report_of(STAR, judged(A1=(4, "I led a team of four"), A2=(4, "I saved the company")))
    assert dim(r, "A2").score is None
    assert dim(r, "A2").na_reason == "no_valid_evidence"
    assert dim(r, "A2").applied_weight == 0
    assert dim(r, "A1").score == 4
    assert dim(r, "A3").na_reason == "not_assessed"
    assert r.score == 100  # hanya A1 yang dihitung
    assert r.coverage == pytest.approx(8 / 95, abs=0.01)  # dan laporannya jujur soal itu


def test_weights_renormalise_to_100():
    q = "I led a team of four"
    r = report_of(STAR, judged(A1=(2, q), A2=(3, q), A3=(4, q)))
    assert sum(d.applied_weight for d in r.dimensions) == pytest.approx(100, abs=0.1)
    # (8*1/3 + 18*2/3 + 18*1) / 44 * 100
    assert r.score == 74


def test_session_score_uses_unrounded_mean():
    q = "I led a team of four"
    r1, r2, r3 = req(STAR, ["A2"]), req(STAR, ["A2"]), req(STAR, ["A2"])
    evs = [AnswerEvaluation(judgements=judged(A2=(s, q))) for s in (3, 3, 4)]
    r = build_report("behavioral", [r1, r2, r3], evs, "fake")
    assert dim(r, "A2").score == 3.5  # 3,33 untuk tampilan
    assert r.score == 78  # (3,333 - 1) / 3, bukan (3,5 - 1) / 3 = 83


def test_no_answers_gives_no_score():
    r = evaluate_interview("screening", [], HeuristicEvaluator())
    assert (r.score, r.readiness, r.signal, r.answers) == (None, None, None, 0)


def test_missing_dimension_reasons():
    r = report_of(STAR, judged(A1=(3, "I led a team of four")))
    assert dim(r, "D3").na_reason == "typed_answer"
    assert dim(r, "N1").na_reason == "not_measured"
    assert dim(r, "A6").na_reason == "no_job_description"
    assert r.fillers is None and r.wpm is None


def test_offsets_are_utf16_like_javascript():
    text = "😊😊 I led a team of four."
    r = report_of(text, judged(A1=(3, "I led a team of four")))
    q = r.answer_details[0].scores[0].quotes[0]
    assert (q.start, q.end) == (5, 25)
    units = text.encode("utf-16-le")
    assert units[q.start * 2 : q.end * 2].decode("utf-16-le") == q.text


@pytest.mark.parametrize("kind", ["gibberish", "keyword_list", "manipulation"])
def test_non_answer_scores_one_even_if_backend_says_four(kind):
    ev = AnswerEvaluation(
        kind=kind,
        judgements=judged(A1=(4, STUFFING), A2=(4, STUFFING)),
        star=[StarQuote(label="action", quote="I decided")],
        rewrite="I led a great team.",
    )
    r = build_report("behavioral", [req(STUFFING, mode="voice", ms=60_000)], [ev], "fake")
    assert r.score == 0 and r.signal == "strongNo"
    a = r.answer_details[0]
    assert {s.score for s in a.scores} == {1}  # tempo bicara yang rapi tidak menolong
    assert a.star == [] and "great team" not in a.rewrite


def test_off_topic_caps_relevance_only():
    ev = AnswerEvaluation(kind="off_topic", judgements=judged(A1=(4, STAR), A2=(3, STAR)))
    r = build_report("behavioral", [req(STAR)], [ev], "fake")
    assert dim(r, "A1").score == 1 and dim(r, "A2").score == 3


# -- aturan cadangan --------------------------------------------------------


def rules(text: str, **kw):
    return evaluate_interview("behavioral", [req(text, **kw)], HeuristicEvaluator())


def test_rules_rank_answers_sensibly():
    strong, weak = rules(STAR).score, rules("It was okay, we just talked about it.").score
    assert rules(STUFFING).score == 0
    assert rules(GIBBERISH).score == 0
    assert weak < 25
    assert strong >= 60


def test_rules_never_give_four_and_never_score_what_they_cannot_read():
    r = rules(STAR, dims=("A1", "A2", "A3", "A5", "A8", "A9", "D1", "D5"))
    assert max(d.score for d in r.dimensions if d.score) == 3
    for d in ("A5", "D1", "D5"):
        assert dim(r, d).score is None and dim(r, d).na_reason == "not_assessed"


@pytest.mark.parametrize(
    "text",
    [STAR, "Yes.", "Money.", "No, thank you.", "I like data because it helps people decide.",
     "I handled customer complaints at a bakery, listened to them, and offered a refund."],
)  # fmt: skip
def test_normal_answers_pass_the_gate(text):
    assert answer_kind(text) == "genuine"


@pytest.mark.parametrize("text", [STUFFING, GIBBERISH, "a" * 4000, "12345 67890 !!!", "???"])
def test_junk_does_not_pass_the_gate(text):
    assert answer_kind(text) != "genuine"


def test_rules_rewrite_uses_only_candidate_sentences_and_blanks():
    a = rules("I decided to call the client myself.").answer_details[0]
    assert "I decided to call the client myself." in a.rewrite
    assert "[Result:" in a.rewrite and "[Situation:" in a.rewrite


# -- runner -----------------------------------------------------------------


class Flaky:
    name = "flaky"

    def __init__(self, failures: int, retryable: bool = True):
        self.failures, self.retryable, self.calls = failures, retryable, 0
        self.lock = threading.Lock()

    def evaluate(self, request, timeout_s):
        with self.lock:
            self.calls += 1
            fail = self.calls <= self.failures
        if fail:
            raise EvaluatorError("http_503", retryable=self.retryable)
        return AnswerEvaluation(judgements=judged(A1=(3, "I led a team of four")))


def run(backend, **kw):
    return evaluate_interview("behavioral", [req(STAR), req(STAR)], backend, sleep=lambda _: None, **kw)


def test_temporary_errors_are_retried():
    r = run(Flaky(2), fallback=HeuristicEvaluator())
    assert (r.evaluator, r.evaluator_fallback) == ("flaky", False)


def test_fallback_scores_the_whole_report_and_says_so():
    r = run(Flaky(1, retryable=False), fallback=HeuristicEvaluator())
    assert (r.evaluator, r.evaluator_fallback, r.fallback_reason) == ("rules-v2", True, "http_503")


def test_without_fallback_the_error_is_raised():
    with pytest.raises(EvaluatorError):
        run(Flaky(99))


def test_budget_stops_endless_retries():
    started = time.monotonic()
    r = evaluate_interview(
        "behavioral", [req(STAR)], Flaky(99), HeuristicEvaluator(), budget_s=2
    )
    assert r.evaluator_fallback and time.monotonic() - started < 4
