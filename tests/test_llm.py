"""Tests that ClaudeModel keeps the conversation and the tool calls by reply id. It uses a fake client,
without a key or network."""
import json
from types import SimpleNamespace

import anthropic
import httpx2 as httpx  # the HTTP library of the Anthropic SDK
import pytest

from padelbuddy import config
from padelbuddy.llm import NOT_RUN, ClaudeModel, explain, talk

def text(words):
    return SimpleNamespace(type="text", text=words)

def tool_use(call_id, name, arguments):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=arguments)

class FakeMessages:
    """Answers each request with the next (stop_reason, content) we wrote, or with a numbered text."""

    def __init__(self, script=()):
        self.script, self.sent = list(script), []

    def create(self, **request):
        self.sent.append(request)
        number = len(self.sent)
        stop, content = self.script.pop(0) if self.script else ("end_turn", [text(f"answer {number}")])
        usage = SimpleNamespace(input_tokens=10, cache_creation_input_tokens=1000,
                                cache_read_input_tokens=4000, output_tokens=5)
        return SimpleNamespace(id=f"msg_{number}", stop_reason=stop, content=content,
                               model="claude-haiku-5-5", usage=usage)

def fake_model(script=(), declarations=()):
    model = ClaudeModel(declarations)
    model.client = SimpleNamespace(messages=FakeMessages(script))
    return model

DECLARATIONS = [{"type": "function", "name": "list_players", "description": "List the players.",
                 "parameters": {"type": "object", "properties": {}}}]

def test_the_second_message_carries_the_first():
    model = fake_model()
    first = model.send_text("My name is Ana.", None, "Be brief.")
    model.send_text("What is my name?", first.id, "Be brief.")
    sent = model.client.messages.sent[1]["messages"]
    assert [turn["role"] for turn in sent] == ["user", "assistant", "user"]

def test_an_unknown_id_raises():
    with pytest.raises(KeyError):
        fake_model().send_text("Hello", "msg_never_sent", "Be brief.")

def test_a_saved_conversation_continues():
    model = fake_model()
    model.continue_from("chat-1", [("user", "My name is Ana."), ("assistant", "Hello, Ana.")])
    model.send_text("What is my name?", "chat-1", "Be brief.")
    sent = model.client.messages.sent[0]["messages"]
    assert [turn["role"] for turn in sent] == ["user", "assistant", "user"]
    assert sent[1]["content"][0].text == "Hello, Ana."

def test_talk_remembers_the_name(capsys):
    model = fake_model()
    talk(model)
    assert capsys.readouterr().out == "answer 1\nanswer 2\n"

def test_declarations_go_under_claudes_keys():
    model = fake_model(declarations=DECLARATIONS)
    model.send_text("Who plays?", None, "Be brief.")
    assert model.client.messages.sent[0]["tools"] == [
        {"name": "list_players", "description": "List the players.",
         "input_schema": {"type": "object", "properties": {}}}]

def test_a_tool_call_and_its_result():
    model = fake_model([("tool_use", [tool_use("toolu_1", "list_players", {})])], DECLARATIONS)
    reply = model.send_text("Who plays?", None, "Be brief.")
    assert reply.status == "requires_action"
    assert (reply.calls[0].name, reply.calls[0].arguments) == ("list_players", {})
    final = model.send_results([("toolu_1", {"players": []})], reply.id)
    result = model.client.messages.sent[1]["messages"][-1]["content"][0]
    assert result == {"type": "tool_result", "tool_use_id": "toolu_1", "content": '{"players": []}'}
    assert model.client.messages.sent[1]["system"] == "Be brief."  # the instruction is sent again
    assert final.status == "completed"

def test_the_model_reads_the_names_with_accents():
    model = fake_model([("tool_use", [tool_use("toolu_1", "list_players", {})])], DECLARATIONS)
    reply = model.send_text("Who plays?", None, "Be brief.")
    model.send_results([("toolu_1", {"name": "Lourenço Lima"})], reply.id)
    result = model.client.messages.sent[1]["messages"][-1]["content"][0]
    assert result["content"] == '{"name": "Lourenço Lima"}'

def test_an_open_call_is_answered_before_a_new_message():
    model = fake_model([("tool_use", [tool_use("toolu_1", "list_players", {})])], DECLARATIONS)
    reply = model.send_text("Who plays?", None, "Be brief.")
    model.send_text("Never mind.", reply.id, "Be brief.")
    content = model.client.messages.sent[1]["messages"][-1]["content"]
    assert content[0] == {"type": "tool_result", "tool_use_id": "toolu_1", "content": NOT_RUN}
    assert content[1] == {"type": "text", "text": "Never mind."}

def test_a_message_costs_the_sum_of_its_requests():
    model = fake_model([("tool_use", [tool_use("c1", "list_players", {})])], DECLARATIONS)
    reply = model.send_text("Who plays?", None, "Be brief.")
    one = (10 * 0.10 + 1000 * 0.125 + 4000 * 0.01 + 5 * 0.50) / 1_000_000
    assert model.spent == pytest.approx(one) and model.sizes[reply.id] == 5015
    model.send_results([("c1", {"players": []})], reply.id)
    assert model.spent == pytest.approx(2 * one)

def test_only_the_coach_uses_the_cache():
    coach, summary = fake_model(declarations=DECLARATIONS), fake_model()
    for model in (coach, summary):
        model.send_text("Hello", None, "Be brief.")
    assert coach.client.messages.sent[0]["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" not in summary.client.messages.sent[0]  # it has no second request to read it

def test_the_trace_has_the_tokens_of_the_cache(spans):
    fake_model().send_text("Hello", None, "Be brief.")
    [call] = spans()
    assert json.loads(call.attributes["langfuse.observation.usage_details"]) == {
        "input": 10, "output": 5, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 4000}

def test_a_refused_reply_does_not_stay_in_the_conversation():
    model = fake_model([("refusal", [text("I can't")])])
    reply = model.send_text("One", None, "Be brief.")
    assert reply.status == "refusal"
    model.send_text("Two", reply.id, "Be brief.")
    assert [(m["role"], m["content"][0]["text"]) for m in model.client.messages.sent[1]["messages"]] == [
        ("user", "One"), ("user", "Two")]

def failed(status):
    response = httpx.Response(status, request=httpx.Request("POST", "https://api.anthropic.com"))
    return anthropic.APIStatusError("failed", response=response, body=None)

def test_a_failure_is_explained_by_its_status():
    assert "Wait a minute" in explain(failed(429))
    assert "Try again in a moment" in explain(failed(529))
    for status in (400, 401, 402, 404):
        assert "Trying again will not help" in explain(failed(status))
    request = httpx.Request("POST", "https://api.anthropic.com")
    assert "internet" in explain(anthropic.APIConnectionError(request=request))
    assert "KeyError" in explain(KeyError("msg_1"))

def test_the_log_has_the_message_of_the_api_but_not_what_the_user_wrote(capsys):
    assert "failed" not in explain(failed(400))  # the user reads the simple sentence
    assert "(APIStatusError): failed" in capsys.readouterr().out
    explain(ValueError("Ana Silva"))
    assert "Ana Silva" not in capsys.readouterr().out

def test_the_effort_in_config_is_sent():
    model = fake_model()
    model.send_text("Hello", None, "Be brief.")
    assert model.client.messages.sent[0]["output_config"] == {"effort": config.EFFORT}

def test_only_llm_imports_the_anthropic_sdk():
    modules = (config.ROOT / "padelbuddy").glob("*.py")
    assert [m.name for m in modules if "import anthropic" in m.read_text(encoding="utf-8")] == ["llm.py"]
