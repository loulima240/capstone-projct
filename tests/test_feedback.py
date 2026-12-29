"""Tests the reports about the site, both what is saved and what is refused."""
import re

import pytest
from pymongo.errors import ServerSelectionTimeoutError

from padelbuddy import config, feedback, store
from web import draw
from web import feedback as window


class SessionState(dict):
    """Works like st.session_state outside the app, a dict where the keys are also attributes."""
    __getattr__, __setattr__ = dict.__getitem__, dict.__setitem__


GOOD = {"kind": "problem", "place": "Matches", "text": "  The court does not move.  "}


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)


def test_a_report_is_saved_without_who_wrote_it():
    assert feedback.send(GOOD) is None
    assert feedback.send({**GOOD, "kind": "idea", "email": "ana@example.com"}) is None
    first, second = store.make_feedback().all()
    assert first["text"] == "The court does not move."
    assert set(first) == set(second) == {"kind", "place", "text", "at"}


@pytest.mark.parametrize("change", [{"kind": "spam"}, {"place": "Nowhere"}, {"text": "    a "},
                                    {"text": "a" * (feedback.MAX + 1)}])
def test_what_is_wrong_is_not_saved(change):
    assert feedback.send({**GOOD, **change}) == feedback.WORDS[next(iter(change))]
    assert store.make_feedback().all() == []


def test_every_page_of_the_site_can_be_chosen():
    common = (draw.WEB / "common.js").read_text(encoding="utf-8")
    pages = re.findall(r'"(\w+)"', "".join(re.findall(r"const (?:PAGES|ALL) = \[(.*?)\]", common)))
    assert set(pages) <= set(feedback.PLACES)


@pytest.mark.parametrize("fails", [False, True])
def test_the_window_gets_an_answer_to_each_report(monkeypatch, fails):
    def no_database():
        raise ServerSelectionTimeoutError("cluster0.example.net: timed out")
    if fails:
        monkeypatch.setattr(store, "make_feedback", no_database)
    state = SessionState({window.KEY: SessionState(report={**GOOD, "number": 7})})
    monkeypatch.setattr(window.st, "session_state", state)
    window.save()
    assert state.feedback_answer["number"] == 7
    assert bool(state.feedback_answer["problem"]) == fails
    assert fails or len(store.make_feedback().all()) == 1
