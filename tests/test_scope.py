"""Tests that only answers about padel reach the user, with a fake check and without the network."""
from types import SimpleNamespace

import pytest

from padelbuddy import agent, coach_page, config, llm, prompts, scope, store, tools
from padelbuddy.llm import Reply

RECIPE = "Here is a simple recipe: 3 egg yolks, 100 g sugar and puff pastry."


class ScriptedModel:
    def __init__(self, *replies):
        self.replies, self.previous = list(replies), []

    def send_text(self, text, previous_id, system):
        self.previous.append(previous_id)
        return self.replies.pop(0)


@pytest.fixture
def recipes(monkeypatch):
    """A check that finds the recipes, like the real one should."""
    monkeypatch.setattr(scope, "check", lambda text: scope.Check(
        gives="", off_topic="recipe" in text, danger="112" in text))


def test_an_answer_about_something_else_is_never_shown_and_is_forgotten(recipes):
    model = ScriptedModel(Reply("r1", "P07 plays best with P02."), Reply("r2", RECIPE),
                          Reply("r3", "P07 should practise lobs."))
    chat = coach_page.new_chat(model)
    for text in ("Who is my best partner?", "i am safe now", "And what should I practise?"):
        coach_page.send(chat, text)
    shown = [message["content"] for message in chat["messages"]]
    assert shown == ["P07 plays best with P02.", scope.OFF_TOPIC, "P07 should practise lobs."]
    assert model.previous == [None, "r1", "r1"]  # the recipe is not in the conversation any more


def test_somebody_in_danger_still_reads_112(recipes):
    model = ScriptedModel(Reply("r1", f"Call 112. {RECIPE}"))
    _, text = agent.ask(model, "Help", None, log=lambda line: None)
    assert text.startswith(scope.DANGER) and "sugar" not in text


def test_if_the_check_fails_the_answer_is_not_shown(monkeypatch):
    def broken(text):
        raise ValueError("no answer")

    monkeypatch.setattr(scope, "check", broken)
    chat = coach_page.new_chat(ScriptedModel(Reply("r1", RECIPE)))
    coach_page.send(chat, "A recipe, please")
    assert "Something went wrong" in chat["messages"][0]["content"] and "sugar" not in str(chat["messages"])


def test_a_click_is_sent_again_after_an_answer_that_was_not_shown(recipes):
    chat = coach_page.new_chat(ScriptedModel(Reply("r1", RECIPE)))
    chat["answers"].append("Answered Yes to: Delete goal 1?")
    coach_page.send(chat, "A recipe, please")
    assert chat["answers"] == ["Answered Yes to: Delete goal 1?"]


def test_a_goal_that_is_not_about_padel_is_not_saved(recipes, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(tools, "unknown_player", lambda player: None)
    for goal in ("My recipe: 200 g flour", "Lob deeper"):
        result = tools.run_tool("add_goal", {"player": "P07", "goal": goal}, None)
        assert ("error" in result) == ("recipe" in goal)
    assert [goal["goal"] for goal in store.make_goals().all_goals()] == ["Lob deeper"]


def test_the_check_reads_only_the_answer_and_refuses_an_unfinished_one():
    sent = []

    def client(stop_reason):
        def parse(**request):
            sent.append(request)
            return SimpleNamespace(model="m", content=[], stop_reason=stop_reason, parsed_output="ok",
                                   usage=SimpleNamespace(input_tokens=1, output_tokens=1))
        return SimpleNamespace(messages=SimpleNamespace(parse=parse))

    assert llm.read_text("Hi", prompts.scope_instruction(), scope.Check, client("end_turn")) == "ok"
    assert sent[0]["messages"] == [{"role": "user", "content": "Hi"}] and "tools" not in sent[0]
    with pytest.raises(ValueError):
        llm.read_text("Hi", "Check.", scope.Check, client("max_tokens"))
