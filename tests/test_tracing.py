"""Tests the traces without network. We read the spans from memory, as the Langfuse SDK would send
them."""
import os
import subprocess
import sys

import pytest
from opentelemetry.trace import StatusCode

from padelbuddy import agent, config, store, tracing
from padelbuddy.llm import Call, Reply


class ScriptedModel:
    def __init__(self, *replies):
        self.replies = list(replies)

    def send_text(self, text, previous_id, system):
        return self.replies.pop(0)

    def send_results(self, results, previous_id):
        return self.replies.pop(0)


def quiet(line):
    pass


def a_delete_the_user_declines(name, arguments, confirm):
    tracing.confirmation("Delete goal 1 of P07: fewer backhand errors?", False)
    return {"deleted": False}


def test_a_message_is_one_trace_with_its_tool_calls_inside(spans):
    model = ScriptedModel(Reply("r1", "", [Call("c1", "list_players", {})], "requires_action"),
                          Reply("r2", "There are 80 players.", [], "completed"))
    agent.ask(model, "How many players?", None, log=quiet, run_tool=lambda n, a, c: {"players": []})
    tool, root = spans()  # in the order they ended
    assert root.parent is None  # the message starts its own trace
    assert tool.parent == root.context  # the tool call is inside it
    assert tool.name == "list_players"


@pytest.mark.parametrize("content", [False, True])
def test_what_was_written_is_traced_only_when_turned_on(monkeypatch, spans, content):
    monkeypatch.setattr(config, "TRACE_CONTENT", content)
    model = ScriptedModel(Reply("r1", "", [Call("c1", "delete_goal", {"id": 1})], "requires_action"),
                          Reply("r2", "I kept your goal.", [], "completed"))
    agent.ask(model, "Delete my backhand goal.", None, log=quiet, run_tool=a_delete_the_user_declines)
    exported = "".join(span.to_json() for span in spans())  # everything that would be sent
    assert ("backhand" in exported) is content
    assert "declined" in exported  # the answer is always recorded, and a no is a normal result


def test_a_message_without_an_answer_is_marked_as_an_error(spans):
    model = ScriptedModel(Reply("r1", "P07 is weakest at", [], "incomplete"))
    agent.ask(model, "Weak point of P07?", None, log=quiet)
    (root,) = spans()
    assert root.status.status_code is StatusCode.ERROR  # Langfuse shows level ERROR
    assert root.status.description == "stopped_early"


def test_an_error_a_tool_returns_is_marked_on_the_tool_and_not_on_the_message(monkeypatch, spans, tmp_path):
    goals = store.FileGoals(tmp_path / "goals.json")  # it is empty, so no goal has id 99
    monkeypatch.setattr(store, "make_store", lambda: goals)
    model = ScriptedModel(Reply("r1", "", [Call("c1", "delete_goal", {"id": 99})], "requires_action"),
                          Reply("r2", "There is no goal with that id.", [], "completed"))
    agent.ask(model, "Delete goal 99.", None, log=quiet)
    tool, root = spans()
    assert tool.status.status_code is StatusCode.ERROR
    assert tool.status.description == "not_found"
    assert root.status.status_code is StatusCode.UNSET  # the coach recovered and answered


def test_an_exception_is_traced_by_its_type_and_not_by_its_message(spans):
    with pytest.raises(ValueError, match="Ana Silva"), tracing.agent_turn("read results photo"):
        with tracing.model_call("a-model", "[image]"):
            raise ValueError("Ana Silva 6-4 is not valid")  # as when a reading does not fit the schema
    call, root = spans()
    for span in (call, root):
        assert span.status.status_code is StatusCode.ERROR and span.status.description == "ValueError"
        assert "Ana Silva" not in span.to_json()


def test_without_langfuse_keys_nothing_is_sent_or_said():
    code = "from padelbuddy import tracing\ntracing.setup()\nwith tracing.agent_turn('Hi'): pass"
    # Empty keys are used instead of the ones in .env. We need a new Python process, because this one
    # already has the test client.
    env = {**os.environ, "LANGFUSE_PUBLIC_KEY": "", "LANGFUSE_SECRET_KEY": ""}
    ran = subprocess.run([sys.executable, "-c", code], check=False, env=env, capture_output=True)
    assert ran.stderr == b""  # no warning, no failed upload, no traceback


def test_each_model_call_is_recorded_once():
    # The Anthropic SDK can also record a span for every request, so we turn it off, or the cost would be
    # counted twice.
    from padelbuddy.llm import ClaudeModel
    assert ClaudeModel().client._open_telemetry["traces"]["enabled"] is False
