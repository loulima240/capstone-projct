"""
The only module that imports the Anthropic SDK.

Follows Week 11, "Two SDKs", section 8: a reply type and one class per provider.
We use one provider, so there is only ClaudeModel (no GeminiModel, no make_model).
As the robust version of section 8 does, the reply also carries the tool calls and
one status, and there are two ways to send: a text, or the results of the tools.
"""
import json
from dataclasses import dataclass, field

import anthropic

from padelbuddy import config, tracing

# Each provider's own words for why a reply ended, translated once, here (Week 11, section 2).
STATUS = {"end_turn": "completed", "tool_use": "requires_action",
          "max_tokens": "incomplete", "refusal": "refusal"}

NOT_RUN = "Not run: the user sent a new message."


class CutOff(Exception):
    """The answer reached its token limit before it was complete."""


@dataclass
class Call:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    id: str
    text: str
    calls: list[Call] = field(default_factory=list)
    status: str = "completed"


def explain(error):
    """A failed request in words, by its status code (Week 11): only some are worth a second try."""
    if isinstance(error, anthropic.APIConnectionError):  # no status code: no answer came
        return "The AI could not be reached. Check the internet connection and try again."
    if isinstance(error, CutOff):  # only when a file is read: the same file would be cut off again
        return "It has too many matches to read at once. Try a photo of only some, such as the final rounds."
    status = getattr(error, "status_code", None)
    if status is None:  # not from the API
        return f"Something went wrong ({type(error).__name__}). Try again in a moment."
    if status == 429:
        return "Too many requests, or the app's limit was reached (error 429). Wait a minute and try again."
    if status >= 500:
        return f"The AI service has a problem right now (error {status}). Try again in a moment."
    if status in (401, 403):
        return f"The API key was refused (error {status}). Trying again will not help: check the key."
    if status == 402:
        return "The AI account has a billing problem (error 402). Trying again will not help."
    if status == 404:
        return "The AI model was not found (error 404). Trying again will not help: check MODEL."
    return f"The AI refused the request (error {status}). Trying again will not help."


def text_of(reply):  # the Messages API has no output_text: join the text blocks
    return "".join(block.text for block in reply.content if block.type == "text")


def connect(key=None):
    """The way to Claude: with the key of the visitor, if they gave one, or with ours."""
    # open_telemetry=False: the SDK would record each request too, and Langfuse would count it twice.
    # tracing.py already records it, as the class does.
    return anthropic.Anthropic(api_key=key or config.API_KEY, max_retries=config.MAX_RETRIES,
                               open_telemetry=False)


def key_problem(key):
    """What is wrong with the key of a visitor, or None. Asking for the model costs nothing."""
    if not (key.startswith("sk-ant-") and key.isascii()):
        return "This is not a Claude API key: it starts with sk-ant-."
    try:
        connect(key).models.retrieve(config.MODEL)
    except anthropic.AuthenticationError:
        return "Claude did not accept this key. Check that you copied all of it."
    except Exception as error:
        return explain(error)
    return None


class ClaudeModel:
    def __init__(self, declarations=(), key=None):
        self.client = connect(key)
        # The same three things as the declarations, under Claude's keys (Week 11, section 4).
        self.tools = [{"name": d["name"], "description": d["description"], "input_schema": d["parameters"]}
                      for d in declarations]
        self.saved = {}  # reply id -> (the instruction, the conversation up to that reply)

    def send_text(self, text, previous_id, system):
        # An unknown id raises: never a silent fresh start.
        earlier = self.saved[previous_id][1] if previous_id else []
        content = [{"type": "text", "text": text}]
        # A call left without its result makes the next request a 400 (Week 11, section 4):
        # answer every open call first, in the same turn.
        if earlier and earlier[-1]["role"] == "assistant":
            content = [{"type": "tool_result", "tool_use_id": block.id, "content": NOT_RUN}
                       for block in earlier[-1]["content"] if block.type == "tool_use"] + content
        return self._send(system, [*earlier, {"role": "user", "content": content}])

    def send_results(self, results, previous_id):
        """results: (call id, the dict run_tool returned), in the order of the calls."""
        system, earlier = self.saved[previous_id]
        content = [{"type": "tool_result", "tool_use_id": call_id, "content": json.dumps(result)}
                   for call_id, result in results]
        return self._send(system, [*earlier, {"role": "user", "content": content}])

    def _send(self, system, messages):
        request = dict(model=config.MODEL, max_tokens=config.MAX_TOKENS, system=system, messages=messages,
                       output_config={"effort": config.EFFORT})
        if self.tools:
            request["tools"] = self.tools
        with tracing.model_call(config.MODEL, messages[-1]["content"]) as generation:
            reply = self.client.messages.create(**request)
            calls = [Call(block.id, block.name, block.input)
                     for block in reply.content if block.type == "tool_use"]
            tracing.model_result(generation, reply.model, text_of(reply), [c.__dict__ for c in calls],
                                 reply.usage.input_tokens, reply.usage.output_tokens)
        self.saved[reply.id] = (system, [*messages, {"role": "assistant", "content": reply.content}])
        return Reply(reply.id, text_of(reply), calls, STATUS.get(reply.stop_reason, "incomplete"))


def talk(model):
    # Week 11, section 8: two messages, the second needs the first.
    previous = None
    for text in ["My name is Ana.", "What is my name?"]:
        reply = model.send_text(text, previous, system="Answer in one short sentence.")
        previous = reply.id
        print(reply.text)


if __name__ == "__main__":
    # Try it by hand (needs ANTHROPIC_API_KEY in .env):  uv run python -m padelbuddy.llm
    talk(ClaudeModel())
