"""Tests the report of a match with a fake client, without a key or network."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, llm, match_page, match_report
from padelbuddy.schemas import Finding, MatchReport, Number
from web import draw

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "matches.py")
MATCH = {"id": "G1", "teams": ["Ana Reis & Rui Costa", "Eva Luz & Gil Dias"], "points": [60, 52],
         "types": [{"shot_type": "serve", "shots": [50, 48], "errors": [2, 5], "winners": [3, 1]}],
         "players": [{"name": "Ana Reis", "metres": 2431, "shots": 200, "errors": 12, "winners": 9},
                     {"name": "Eva Luz", "metres": 0, "shots": 0, "errors": 0, "winners": 0}]}

@pytest.fixture(autouse=True)
def one_match(monkeypatch):
    monkeypatch.setattr(match_page, "page_data", lambda game: MATCH)
    write = match_report.write  # some tests put another function in its place
    write.cache_clear()
    yield
    write.cache_clear()

def finding(text, **numbers):
    """finding("...", errors="12") uses the number 'Ana Reis: errors'."""
    return Finding(text=text, numbers=[Number(name=f"Ana Reis: {name}", value=value)
                                       for name, value in numbers.items()])

GOOD = finding("Ana Reis hit 9 winners.", winners="9")
WRONG = finding("Ana Reis hit 19 winners.", winners="19")

class FakeClient:
    """Always answers with a report that has these findings, and keeps the requests."""

    def __init__(self, *strengths, stop_reason="end_turn"):
        self.answer = MatchReport(strengths=list(strengths), errors=[], practise=[]) if strengths else None
        self.stop_reason, self.sent, self.messages = stop_reason, [], self

    def parse(self, **request):
        self.sent.append(request)
        return SimpleNamespace(parsed_output=self.answer, model="claude-haiku-5-5",
                               stop_reason=self.stop_reason,
                               usage=SimpleNamespace(input_tokens=900, output_tokens=300,
                                                     cache_creation_input_tokens=0,
                                                     cache_read_input_tokens=0))

def test_the_facts_are_the_numbers_of_the_page():
    known = match_report.facts("G1")
    assert known["Ana Reis & Rui Costa: points won"] == "60"
    assert known["Eva Luz & Gil Dias: double faults"] == "5"
    assert known["Ana Reis & Rui Costa: aces"] == "3"
    assert known["Ana Reis: errors in every 100 shots"] == "6.0"
    assert known["Ana Reis: kilometres run"] == "2.4"
    assert "Eva Luz: errors in every 100 shots" not in known  # she hit no shot

@pytest.mark.parametrize("text, numbers", [
    ("There were 12, 1,204 and 4.5.", {"12", "1204", "4.5"}), ("Three aces, twice", {"3", "2"}),
    ("P07 played well", set()), ("6-4", {"6", "4"}), ("One of the best", set())])
def test_the_numbers_in_a_text(text, numbers):
    assert match_report.numbers_in(text) == numbers

@pytest.mark.parametrize("checked, reason", [
    (GOOD, None),
    (finding("Ana Reis hit nine winners.", winners="9"), None),
    (finding("Ana Reis made 6.0% errors.", **{"errors in every 100 shots": "6.0%"}), None),
    (WRONG, "is 9, not 19"),
    (finding("Ana Reis hit 19 winners.", winners="9"), "it says 19"),
    (finding("Ana Reis hit 9 winners and three aces.", winners="9"), "it says 3"),
    (finding("Ana Reis hit 9 smashes.", smashes="9"), "is not in the numbers"),
    (finding("Eva Luz hit 9 winners.", winners="9"), "without the name Ana Reis"),
    (finding("Ana Reis played well."), "no number behind it")])
def test_each_finding_is_compared_with_the_match(checked, reason):
    found = match_report.problem(checked, match_report.facts("G1"))
    assert reason in found if reason else found is None

def test_only_the_right_findings_are_shown_and_the_match_is_paid_once():
    fake = FakeClient(GOOD, WRONG)
    report = match_report.write("G1", fake)
    assert report == {"strengths": [{"text": GOOD.text, "numbers": [["Ana Reis: winners", "9"]]}],
                      "errors": [], "practise": [], "removed": 1}
    assert match_report.write("G1", fake) == report
    assert len(fake.sent) == 1

def test_if_nothing_is_right_there_is_no_report_and_the_user_can_try_again():
    fake = FakeClient(WRONG)
    for _ in range(2):
        with pytest.raises(match_report.NothingLeft) as failure:
            match_report.write("G1", fake)
    assert len(fake.sent) == 2
    assert "did not match the data" in match_report.explain(failure.value)

def test_an_answer_cut_off_does_not_speak_of_photos():
    with pytest.raises(llm.CutOff) as failure:
        match_report.write("G1", FakeClient(stop_reason="max_tokens"))
    assert match_report.explain(failure.value) == "The answer was too long. Try again."

def test_the_trace_counts_what_was_left_out(spans):
    match_report.write("G1", FakeClient(GOOD, WRONG))
    turn = next(span for span in spans() if span.name == "padelbuddy_match_report")
    assert turn.attributes["langfuse.observation.metadata.removed"] in (1, "1")
    assert turn.attributes["langfuse.observation.metadata.outcome"].strip('"') == "answer"
    assert not any("winners" in str(value) for value in turn.attributes.values())  # only with TRACE_CONTENT

# Tests for the page.

def open_page(monkeypatch, write, key="a key"):
    """Opens the page and asks for the report. Returns the app and what each run sent to matches.js."""
    sent, clicks = [], [{"do": "report"}]
    row = {"id": "G1", "date": "2026-09-01", "sets": [], "points": [60, 52], "winner": 1,
           "teams": MATCH["teams"]}
    monkeypatch.setattr(config, "API_KEY", key)
    monkeypatch.setattr(match_page, "match_rows", lambda player=None: [row])
    monkeypatch.setattr("padelbuddy.tools.run_tool", lambda *args, **more: {"players": [{"player": "P1"}]})
    monkeypatch.setattr(match_report, "write", write)
    monkeypatch.setattr(draw, "draw", lambda name, data, key: (
        sent.append({**data, "report": dict(data["report"])})
        or SimpleNamespace(only=None, act=clicks.pop() if clicks else None)))
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not app.exception
    return app, sent

def test_the_page_says_it_is_writing_and_then_shows_the_report(monkeypatch):
    app, sent = open_page(monkeypatch, lambda game: {"of": game})
    assert [data["report"].get("writing") for data in sent] == [None, True, False]
    assert sent[-1]["report"]["text"] == {"of": "G1"}

def test_a_failure_keeps_the_page_open(monkeypatch):
    def fails(game):
        raise match_report.NothingLeft

    app, sent = open_page(monkeypatch, fails)
    assert "could not be written" in sent[-1]["report"]["problem"]
    assert "text" not in sent[-1]["report"]

def test_without_a_key_nothing_is_written(monkeypatch):
    app, sent = open_page(monkeypatch, lambda game: pytest.fail("it asked the AI"), key="")
    assert [(data["ai"], data["report"]) for data in sent] == [(False, {})]
