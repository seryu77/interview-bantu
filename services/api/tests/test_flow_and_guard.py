"""Pengenalan maksud kandidat, penyaring kalimat Gemini, writer, planner, dan konfigurasi."""

import json

import pytest
from interviewbantu_api.config import REPO_ROOT, Settings
from interviewbantu_api.flow import FlowState, decide, has_no_question, wants_repeat
from interviewbantu_api.guard import safe_acknowledgement, safe_question
from interviewbantu_api.main import build_engine
from interviewbantu_api.plan import (
    Config,
    GeminiPlanner,
    StandardPlanner,
    plan_from_picks,
    standard_plan,
)
from interviewbantu_api.review import SCRIPT_PROBES
from interviewbantu_api.writer import GeminiWriter, Heard, ScriptWriter
from interviewbantu_evaluator.gemini_client import GeminiError
from pydantic import ValidationError


@pytest.mark.parametrize(
    "text",
    ["No.", "No, thank you.", "Nope, I'm good", "Not really.", "I don't have any questions.",
     "Nothing for now, thanks", "I'm good, thanks!", "Thank you, that's all."],
)  # fmt: skip
def test_declines(text):
    assert has_no_question(text)


@pytest.mark.parametrize(
    "text",
    ["No, but what is the salary range?", "Now, what are the hours?", "no but what is the salary range",
     "None so far, but could you describe the team", "Notice period: how long is it",
     "I don't know much about the team, tell me more", "Nothing else, just one question about leave",
     "What does success look like?"],
)  # fmt: skip
def test_questions_are_not_declines(text):
    assert not has_no_question(text)


@pytest.mark.parametrize(
    "text",
    ["Could you repeat the question?", "Sorry, can you say that again?", "Pardon?", "Sorry?",
     "Can you repeat that please", "What was the question again?", "I didn't catch that.",
     "Sorry, I didn't hear you. Could you repeat it?", "Please repeat the question.",
     "Um, could you please rephrase the question?", "Can you repeat? I didn't catch that",
     "Repeat the question please", "Come again?"],
)  # fmt: skip
def test_repeat_requests(text):
    assert wants_repeat(text)


@pytest.mark.parametrize(
    "text",
    ["I asked him to repeat the question.", "Sorry, I have no experience with that.",
     "I didn't get that promotion, so I changed teams.", "I would say that I am patient.",
     "I say it as it is.", "I didn't understand the client at first, so I called him.",
     "What was the question that I asked my manager? It was about scope.", "Okay.",
     "Please say it was a hard year for us."],
)  # fmt: skip
def test_ordinary_answers_are_not_repeat_requests(text):
    assert not wants_repeat(text)


ANSWER = "I led 4 people and moved the feed to a later version."


def test_neutral_acknowledgement_passes():
    ok = "So you moved the feed to a later version."
    assert safe_acknowledgement(ok, ANSWER) == ok
    assert safe_acknowledgement("Okay, a team of 4 people then.", ANSWER)
    # Kata yang sama bisa netral bila membicarakan cerita kandidat.
    assert safe_acknowledgement("So the app brought quick user feedback.", ANSWER)
    assert safe_acknowledgement("Okay, you ranked the missing features.", ANSWER)


@pytest.mark.parametrize(
    "text",
    ["That's a great example.", "Your answer scores 4 out of 4.", "Here is some feedback for you.", "The result was missing there.", "That was too short.",
     "**Thanks** for that.", "Thanks for sharing 😊.", "So you moved the feed to a", "",
     "Okay. And what about your religion?", "So you are married then.", "We value that at our company.",
     "So you led 12 people there.", "First one.\nSecond one.", "Okay. Noted. Thank you.",
     "Thank you \u2014 noted.", "word " * 30 + "end.", "That was impressive work there."],
)  # fmt: skip
def test_bad_acknowledgements_are_rejected(text):
    assert safe_acknowledgement(text, ANSWER) is None


@pytest.mark.parametrize(
    "text",
    ["Tell me about a time you planned around your family plans.", "Are you married or planning to be?",
     "How would you improve our mobile app for our customers?", "What is your age and how old is your team?",
     "Tell me about a time you led a team. What happened? Why did it work?", "Tell me.",
     "You will answer about the time you led a team.", "Tell me about a time you led # a big team."],
)  # fmt: skip
def test_bad_questions_are_rejected(text):
    assert safe_question(text) is None


def test_good_question_passes():
    q = "Tell me about a time you worked with young children who would not listen. What did you do?"
    assert safe_question(q) == q


class FakeClient:
    model = "fake"

    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def generate(self, *, schema, **kw):
        self.calls.append(kw)
        if isinstance(self.reply, Exception):
            raise self.reply
        return schema.model_validate(self.reply)


CFG = Config(type="behavioral", role="ROLE-MARKER", persona="friendly")
PLAN = standard_plan(CFG, "planner_off")
CORE = 3  # pertanyaan inti kedua, supaya masih ada pertanyaan sesudahnya
BUG = "There was a bug in our payment page two days before the demo and customers could not pay. "


KITA = (
    "Kita handle bug itu bareng-bareng, akhirnya payment jalan lagi sebelum demo dan customer bisa "
    "bayar seperti biasa, jadi demo tetap lanjut sesuai jadwal tanpa masalah."
)
LENGKAP = (
    "Pas magang ada bug di halaman payment dua hari sebelum demo, saya yang cari penyebabnya di log, "
    "terus saya perbaiki, dan akhirnya customer bisa bayar lagi."
)


def said(status="present", quote="", follow_up=""):
    return {"status": status, "quote": quote, "follow_up": follow_up}


def model_says(ack="Okay, so the feed moved to a later version.", stuck=False, **parts):
    return {
        "said": {p: parts.get(p, said(quote="x")) for p in ("situation", "action", "result")},
        "cannot_answer": stuck,
        "acknowledgement": ack,
    }


def next_step(answer, reply=None, state=None, persona="friendly"):
    """Langkah AI setelah satu jawaban, lewat Gemini tiruan atau lewat aturan."""
    c = CFG.model_copy(update={"persona": persona})
    state = state or FlowState(q=CORE)
    writer = ScriptWriter() if reply is None else GeminiWriter(FakeClient(reply), 3)
    heard = Heard(PLAN.questions[CORE], [PLAN.questions[CORE].text], [answer])
    return decide(c, PLAN, state, answer, writer.review(c, heard))


@pytest.mark.parametrize(
    ("answer", "part"),
    [
        ("I discussed it with my team.", "result"),
        ("We just discussed it with the team.", "result"),
        (BUG + "So I discussed it with my team and we split the work between 3 people.", "result"),
        ("Waktu itu ada bug pas hackathon, terus saya cuma diskusi sama tim doang.", "result"),
        (BUG + "We looked for the cause and in the end the demo went ahead.", "action"),
        (KITA, "action"),
        ("I rewrote the search and it was finally fast.", "situation"),
        ("It was okay.", "situation"),
        (BUG + "I traced it to a wrong key, and in the end payments worked again.", None),
        (LENGKAP, None),
        ("I don't remember a situation like that.", None),
        ("Saya belum pernah mengalami itu.", None),
        (BUG + "I am still fixing it with a new key, belum ada hasilnya.", None),
    ],
)  # fmt: skip
def test_rules_ask_for_the_part_that_is_missing(answer, part):
    d = next_step(answer)
    assert (d.state.probed_parts or [None])[0] == part
    assert d.steps[0].kind == ("probe" if part else "ask")


def test_same_part_is_never_asked_twice_and_two_is_the_limit():
    st, asked = FlowState(q=CORE), []
    while (d := next_step("It was okay.", state=st)).steps[0].kind == "probe":
        st = d.state
        asked.append(d.steps[0].line)
    assert len(asked) == len(set(asked)) == 2
    assert d.state.q == CORE + 1 and d.state.probed_parts == [] and d.state.probes == 2
    assert next_step("It was okay.", state=FlowState(q=CORE, probes=5)).steps[0].kind == "ask"


def test_session_saved_before_this_rule_is_not_probed_again():
    assert next_step("It was okay.", state=FlowState(q=CORE, probed=True)).steps[0].kind == "ask"


def test_model_follow_up_is_used_for_the_missing_part():
    probe = "And once you'd talked it through, what changed with the bug you mentioned?"
    reply = model_says(
        ack="Okay, so you took the bug to your team.",
        situation=said(quote="bug in our payment page"),
        action=said(quote="I discussed it"),
        result=said("missing", follow_up=probe),
    )
    d = next_step(BUG + "I discussed it with my team.", reply)
    assert d.steps[0].draft == f"Okay, so you took the bug to your team. {probe}"
    assert d.state.probed_parts == ["result"] and d.state.asked == probe


def test_model_cannot_claim_a_part_without_real_evidence():
    d = next_step(
        BUG + "I discussed it with my team.", model_says(result=said(quote="sales doubled"))
    )
    assert d.state.probed_parts == ["result"]
    assert d.steps[0].line == SCRIPT_PROBES["friendly"]["result"][1]
    # "We" saja bukan peran pribadi, walau model menganggapnya cukup.
    d = next_step(BUG + "We fixed it.", model_says(action=said(quote="We fixed it")))
    assert d.state.probed_parts == ["action"]


@pytest.mark.parametrize(
    "bad",
    ["Did it work?", "Was it because the server was old, or what?", "What was your great result?", "What did we do at our company?",
     "What happened to the 50 users?", "Are you married, and how is it?", "Tell me the result.", "What happened? And why?", ""],
)  # fmt: skip
def test_unsafe_follow_ups_use_the_scripted_question(bad):
    d = next_step(
        BUG + "I discussed it with my team.", model_says(result=said("missing", follow_up=bad))
    )
    assert d.steps[0].line == SCRIPT_PROBES["friendly"]["result"][1]


def test_candidate_without_an_example_is_not_pushed():
    missing = said("missing", follow_up="What happened then?")
    reply = model_says(stuck=True, situation=missing, action=missing, result=missing)
    assert next_step("Hmm, that never came up for me.", reply).steps[0].kind == "ask"


def test_every_scripted_follow_up_is_open_and_neutral():
    for persona in SCRIPT_PROBES.values():
        for ack, question in persona.values():
            assert safe_acknowledgement(ack, "") == ack or len(ack.split()) < 2
            assert question.endswith("?")


def test_planned_question_is_always_spoken_as_written():
    good = BUG + "I replaced the key and payments worked again."
    d = next_step(
        good, model_says(**{p: said(quote="bug") for p in ("situation", "action", "result")})
    )
    line = GeminiWriter(FakeClient({}), 3).write(CFG, d.steps[0], "", good)
    assert (
        line.text == f"Okay, so the feed moved to a later version. {PLAN.questions[CORE + 1].text}"
    )
    assert line.writer == "gemini:fake"


def test_candidate_text_never_reaches_the_system_prompt():
    c = FakeClient(model_says())
    heard = Heard(PLAN.questions[CORE], ["Q?", "F?"], [ANSWER, "More."], "Next?")
    GeminiWriter(c, 3).review(CFG, heard)
    call = c.calls[0]
    assert call["timeout_s"] == 3
    assert "ROLE-MARKER" not in call["system"] and ANSWER not in call["system"]
    sent = json.loads(call["content"])
    assert sent["answers"] == [ANSWER, "More."] and sent["follow_ups_already_asked"] == ["F?"]


@pytest.mark.parametrize(
    "reply", [GeminiError("timeout"), model_says(ack="Excellent answer, 10 out of 10.")]
)
def test_failed_or_unsafe_reply_falls_back_to_script(reply):
    d = next_step(BUG + "I discussed it with my team.", reply)
    line = GeminiWriter(FakeClient({}), 3).write(CFG, d.steps[0], "", "")
    assert line.text == " ".join(SCRIPT_PROBES["friendly"]["result"])
    assert line.writer == "script-v1"


def test_candidate_question_gets_a_real_answer():
    good = "Usually the first month is about learning the product. The hiring team can confirm the details."
    writer = GeminiWriter(FakeClient({"reply": good}), 3)
    assert writer.reply(CFG, "What does the first month look like?") == good
    last = FlowState(q=len(PLAN.questions) - 1)
    d = decide(CFG, PLAN, last, "What does the first month look like?", reply=good)
    assert d.steps[0].line == good and d.done
    for bad in ("We pay 900 dollars.", "Your answers were weak.", "It is fun. Any more?"):
        assert GeminiWriter(FakeClient({"reply": bad}), 3).reply(CFG, "How much is the pay?") == ""


# -- planner ----------------------------------------------------------------

JD = (
    "We are hiring a Product Intern. You will talk to users every week, prioritise the backlog with "
    "engineers, and present results to managers. Female, maximum 25 years old, single."
)


def pick(
    quote, name, kind, question="Tell me about a time you had to do exactly this kind of work."
):
    return {"job_quote": quote, "competency": name, "question_type": kind, "question": question}


GOOD = [
    pick("talk to users every week", "User research", "learning", "Tell me about a time you learned from users."),
    pick("prioritise the backlog with engineers", "Prioritisation", "pressure", "Describe a time you chose between two urgent tasks."),
    pick("present results to managers", "Presenting", "influence", "Tell me about a time you presented results to senior people."),
]  # fmt: skip


def plan_with(picks, **kw):
    cfg = Config(type="behavioral", role="Product Intern", persona="friendly", jd=JD, **kw)
    client = FakeClient(picks if isinstance(picks, Exception) else {"picks": picks})
    return GeminiPlanner(client, 5).plan(cfg)


def test_plan_from_job_description():
    p = plan_with(GOOD)
    assert (p.source, p.reason) == ("job_description", None)
    assert all(c.job_quote in JD for c in p.competencies)
    core = [q for q in p.questions if q.phase == "core"]
    assert [q.competency for q in core] == ["c1", "c2", "c3"]
    assert core[1].text == "Describe a time you chose between two urgent tasks."
    assert all("A6" in q.targets for q in core)  # ada lowongan, jadi kecocokannya diuji


@pytest.mark.parametrize(
    "picks",
    [
        GeminiError("timeout"),
        [],
        GOOD[:2],
        [*GOOD[:2], pick("lead the whole company", "Leadership", "initiative")],
        [*GOOD[:2], pick("maximum 25 years old", "Energy", "initiative")],
    ],
    ids=["error", "kosong", "kurang dari tiga", "kutipan karangan", "syarat diskriminatif"],
)
def test_unusable_plan_falls_back_and_says_why(picks):
    p = plan_with(picks)
    assert (p.source, p.reason, p.competencies) == ("standard", "planner_failed", [])
    assert len(p.questions) == 6


def test_unsafe_tailored_question_uses_the_bank_question():
    bad = pick(
        "talk to users every week",
        "User research",
        "learning",
        "Are you married, and do you learn fast?",
    )
    p = plan_with([bad, *GOOD[1:]])
    assert p.questions[2].text == "Tell me about a time you had to learn something new quickly."


@pytest.mark.parametrize(
    ("jd", "reason"),
    [("", "no_job_description"), ("Nice job", "job_description_too_short"), (JD, "planner_off")],
)
def test_standard_plan_gives_its_reason(jd, reason):
    cfg = Config(type="screening", role="Intern", persona="firm", jd=jd)
    assert StandardPlanner().plan(cfg).reason == reason


def test_picks_with_unknown_category_are_dropped():
    from interviewbantu_api.plan import _Pick

    cfg = Config(type="behavioral", role="Intern", persona="firm", jd=JD)
    picks = [_Pick(**{**g, "question_type": "gossip"}) for g in GOOD]
    assert plan_from_picks(cfg, picks, "x") is None


# -- konfigurasi ------------------------------------------------------------


@pytest.fixture
def clean_env(monkeypatch):
    for k in ("IB_INTERVIEWER", "IB_EVALUATOR", "IB_PLANNER", "GEMINI_API_KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(k, raising=False)
    return monkeypatch


@pytest.mark.parametrize("var", ["IB_INTERVIEWER", "IB_EVALUATOR", "IB_PLANNER"])
def test_gemini_mode_without_key_fails_at_startup(clean_env, var):
    clean_env.setenv(var, "gemini")
    with pytest.raises(ValidationError, match="GEMINI_API_KEY kosong"):
        Settings(_env_file=None)


def test_key_from_env_file_enables_gemini(clean_env, tmp_path):
    env = tmp_path / ".env"
    env.write_text("IB_INTERVIEWER=gemini\nGEMINI_API_KEY=fake-key\nGEMINI_MODEL=m\n")
    s = Settings(_env_file=env)
    assert s.use_gemini_writer and s.use_gemini_evaluator and s.use_gemini_planner
    assert s.gemini_api_key.get_secret_value() == "fake-key" and "fake-key" not in repr(s)


def test_errors_do_not_print_env_values(clean_env, tmp_path):
    env = tmp_path / ".env"
    env.write_text("IB_INTERVIEWER=typo\nGEMINI_API_KEY=fake-key\nDATABASE_URL=postgres://pw\n")
    with pytest.raises(ValidationError) as e:
        Settings(_env_file=env)
    assert "fake-key" not in str(e.value) and "pw" not in str(e.value)


def test_script_mode_never_uses_gemini(clean_env):
    clean_env.setenv("GEMINI_API_KEY", "fake-key")
    assert not Settings(_env_file=None).uses_gemini


def test_env_file_is_found_from_any_folder():
    assert (REPO_ROOT / "pnpm-workspace.yaml").exists()
    assert REPO_ROOT / ".env" in Settings.model_config["env_file"]


def test_inline_evaluation_is_finished_when_end_returns(monkeypatch):
    """Di serverless tidak ada thread latar yang bisa diandalkan setelah respons terkirim."""
    monkeypatch.setenv("IB_DB_PATH", ":memory:")
    monkeypatch.setenv("IB_EVALUATE_INLINE", "true")
    engine = build_engine(Settings(_env_file=None))
    sid = engine.create(
        {"jd": "", "level": "junior", "type": "screening", "role": "QA", "persona": "firm"}
    ).session["id"]
    engine.start(sid)
    engine.end(sid)
    assert engine.get(sid).session["status"] == "completed"
