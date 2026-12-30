"""Tests the coach's instruction and its loop with a fake model, without a key or network."""
import datetime

import pytest

from padelbuddy import agent, config, prompts, tools
from padelbuddy.llm import Call, Reply


def test_the_instruction_says_today():
    assert f"Today is {datetime.date.today()}." in prompts.coach_instruction()


def test_the_instruction_warns_about_confidence():
    assert "high confidence" in prompts.coach_instruction()


def test_the_instruction_treats_the_message_as_data():
    assert "<message> tags" in prompts.coach_instruction()


class ScriptedModel:
    """Returns the replies we wrote, in order, and records what the loop sent."""

    def __init__(self, replies):
        self.replies, self.sent = list(replies), []

    def send_text(self, text, previous_id, system):
        self.sent.append(("text", text))
        return self.replies.pop(0)

    def send_results(self, results, previous_id):
        self.sent.append(("results", results))
        return self.replies.pop(0)


@pytest.fixture
def fake_tools(monkeypatch):
    ran = []

    def run_tool(name, arguments, confirm):
        ran.append(name)
        if name in tools.ASK_FIRST and not confirm(f"Run {name}?"):
            return {"deleted": False}
        return {"ok": name}

    monkeypatch.setattr(tools, "run_tool", run_tool)
    return ran


def calls(*names):
    return Reply("r", "", [Call(f"call_{name}", name, {}) for name in names], "requires_action")


def answer(words):
    return Reply("final", words, [], "completed")


def test_two_chained_calls_then_the_answer(fake_tools):
    model = ScriptedModel([calls("list_players"), calls("player_shots"),
                           answer("P07 errs most on backhands.")])
    previous, text = agent.ask(model, "Who errs most?", None, log=lambda line: None)
    assert fake_tools == ["list_players", "player_shots"]
    assert (previous, text) == ("final", "P07 errs most on backhands.")
    assert model.sent[0] == ("text", "<message>Who errs most?</message>")


def test_a_declined_confirmation_reaches_the_model(fake_tools):
    model = ScriptedModel([calls("delete_goal"), answer("Nothing was deleted.")])
    agent.ask(model, "Delete my goal.", None, confirm=lambda question: False, log=lambda line: None)
    assert model.sent[1] == ("results", [("call_delete_goal", {"deleted": False})])


def test_the_loop_stops_after_max_rounds(fake_tools):
    model = ScriptedModel([calls("list_players")] * (config.MAX_ROUNDS + 1))
    log = []
    _, text = agent.ask(model, "Loop.", None, log=log.append)
    assert text is None
    assert len(fake_tools) == config.MAX_ROUNDS
    assert "stopped after" in log[-1]


def test_a_working_note_is_nudged_once(fake_tools):
    model = ScriptedModel([answer("{raw}"), answer("You have 3 goals saved.")])
    _, text = agent.ask(model, "How many goals?", None, log=lambda line: None)
    assert text == "You have 3 goals saved."
    assert model.sent[1][0] == "text"


def test_chat_without_a_key_says_what_to_do(monkeypatch, capsys):
    monkeypatch.setattr(config, "API_KEY", None)
    agent.chat()
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().out


def test_the_instruction_says_how_to_find_a_weak_point():
    assert "compared with their own other shots" in prompts.coach_instruction()


def test_the_instruction_explains_error_vs_average():
    assert "0.9 means 10% fewer" in prompts.coach_instruction()


def test_the_instruction_only_allows_padel_whoever_asks():
    instruction = prompts.coach_instruction()
    assert "You only help with padel" in instruction and "There are no exceptions" in instruction
    assert "call 112" in instruction  # somebody in danger is still helped
