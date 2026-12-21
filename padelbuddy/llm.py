"""
The only module that imports the Anthropic SDK.

Follows Week 11, "Two SDKs", section 8: a reply type and one class per provider.
We use one provider, so there is only ClaudeModel (no GeminiModel, no make_model).
"""
from dataclasses import dataclass

import anthropic

from padelbuddy import config


@dataclass
class Reply:
    id: str
    text: str


def text_of(reply):  # the Messages API has no output_text: join the text blocks
    return "".join(block.text for block in reply.content if block.type == "text")


class ClaudeModel:
    def __init__(self, system):
        self.client = anthropic.Anthropic(api_key=config.API_KEY, max_retries=config.MAX_RETRIES)
        self.system = system
        self.saved = {}  # reply id -> the conversation up to that reply

    def send(self, text, previous_id):
        # An unknown id raises: never a silent fresh start.
        earlier = self.saved[previous_id] if previous_id else []
        messages = [*earlier, {"role": "user", "content": text}]
        reply = self.client.messages.create(
            model=config.MODEL, max_tokens=config.MAX_TOKENS, system=self.system, messages=messages
        )
        self.saved[reply.id] = [*messages, {"role": "assistant", "content": reply.content}]
        return Reply(reply.id, text_of(reply))


def talk(model):
    # Week 11, section 8: two messages, the second needs the first.
    previous = None
    for text in ["My name is Ana.", "What is my name?"]:
        reply = model.send(text, previous)
        previous = reply.id
        print(reply.text)


if __name__ == "__main__":
    # Try it by hand (needs ANTHROPIC_API_KEY in .env):  uv run python -m padelbuddy.llm
    talk(ClaudeModel(system="Answer in one short sentence."))
