"""The Coach page with a scripted model: no key, no network, no real data."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, llm, store
from padelbuddy.llm import Call, Reply

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "coach.py")
SCRIPT = []  # the replies the fake model gives, in order
# default_timeout=30: the first run imports pandas and anthropic, slow on a cold PC.


class ScriptedModel:
    def __init__(self, declarations=()):
        pass

    def send_text(self, text, previous_id, system):
        return SCRIPT.pop(0)

    def send_results(self, results, previous_id):
        return SCRIPT.pop(0)


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "API_KEY", "test")
    monkeypatch.setattr(config, "MONGODB_URI", "")  # goals in a JSON file in tmp_path
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(llm, "ClaudeModel", ScriptedModel)
    SCRIPT.clear()


def goals():
    return store.make_store().all_goals()


def test_without_a_key_the_page_says_what_to_set(monkeypatch):
    monkeypatch.setattr(config, "API_KEY", "")
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert "No API key" in app.error[0].value


def test_a_message_gets_the_reply():
    SCRIPT.append(Reply("r1", "P07 plays best with P02.", [], "completed"))
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    app.chat_input[0].set_value("Who does P07 play best with?").run()
    assert not app.exception
    assert app.chat_message[-1].markdown[-1].value == "P07 plays best with P02."


def test_a_delete_waits_for_the_yes_button():
    store.make_store().add_goal({"player": "P07", "goal": "Fewer backhand volley errors"})
    SCRIPT.extend([Reply("r1", "", [Call("c1", "delete_goal", {"id": 1})], "requires_action"),
                   Reply("r2", "Please confirm with the buttons below.", [], "completed")])
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    app.chat_input[0].set_value("Delete my goal").run()
    assert app.warning[0].value == "Delete goal 1 of P07: Fewer backhand volley errors?"
    assert len(goals()) == 1  # nothing deleted before the click
    app.button(key="yes0").click().run()
    assert goals() == [] and not app.warning


def test_no_keeps_the_goal():
    store.make_store().add_goal({"player": "P07", "goal": "Lob deeper"})
    SCRIPT.extend([Reply("r1", "", [Call("c1", "delete_goal", {"id": 1})], "requires_action"),
                   Reply("r2", "Please confirm with the buttons below.", [], "completed")])
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    app.chat_input[0].set_value("Delete my goal").run()
    app.button(key="no0").click().run()
    assert len(goals()) == 1
