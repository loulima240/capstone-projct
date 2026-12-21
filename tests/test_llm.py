"""ClaudeModel keeps the conversation by reply id. A fake client: no key and no network."""
from types import SimpleNamespace

import pytest

from padelbuddy.llm import ClaudeModel, talk


class FakeMessages:
    def __init__(self):
        self.sent = []

    def create(self, **request):
        self.sent.append(request["messages"])
        number = len(self.sent)
        return SimpleNamespace(
            id=f"msg_{number}", content=[SimpleNamespace(type="text", text=f"answer {number}")]
        )


@pytest.fixture
def model():
    model = ClaudeModel(system="Answer in one short sentence.")
    model.client = SimpleNamespace(messages=FakeMessages())
    return model


def test_the_second_message_carries_the_first(model):
    first = model.send("My name is Ana.", None)
    second = model.send("What is my name?", first.id)
    assert second.text == "answer 2"
    sent = model.client.messages.sent[1]
    assert [turn["role"] for turn in sent] == ["user", "assistant", "user"]
    assert sent[0]["content"] == "My name is Ana."


def test_an_unknown_id_raises(model):
    with pytest.raises(KeyError):
        model.send("Hello", "msg_never_sent")


def test_talk_remembers_the_name(model, capsys):
    talk(model)
    assert capsys.readouterr().out == "answer 1\nanswer 2\n"
    assert len(model.client.messages.sent[1]) == 3  # the second request carried the first exchange
