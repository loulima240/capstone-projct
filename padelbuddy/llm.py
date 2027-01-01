"""
Sends the messages and the files to Claude. This is the only module of the app that imports the
Anthropic SDK.

It follows section 8 of the Week 11 notebook ("Two SDKs"), which has a reply type and one
class per provider. We only use Claude, so we didn't need GeminiModel or make_model.
Like the robust version in that section, the reply also has the tool calls and a status,
and we can send either a text or the results of the tools.

read_file() is for a photo or a PDF, and write() is for the report of a match. Their answers follow a
Pydantic schema, with messages.parse from section 5 of the same notebook.
"""
import base64
import json
from dataclasses import dataclass, field

import anthropic
from pydantic import ValidationError

from padelbuddy import config, tracing

# Converts Claude's stop reasons to the status names used in class (Week 11, section 2).
STATUS = {"end_turn": "completed", "tool_use": "requires_action",
          "max_tokens": "incomplete", "refusal": "refusal"}

NOT_RUN = "Not run: the user sent a new message."


class CutOff(Exception):
    """Raised when the answer hits the token limit before it is complete."""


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
    """Explains a failed request to the user, based on the status code (Week 11).
    The text also says if it is worth trying again. The real message goes to the log of the app, for us."""
    # Other errors can quote what the user wrote, such as a name in a photo, so we only log their type.
    message = f": {error}" if isinstance(error, (anthropic.APIError, CutOff)) else ""
    print(f"The AI request failed ({type(error).__name__}){message}")
    if isinstance(error, anthropic.APIConnectionError):  # we got no answer, so there is no status code
        return "The AI could not be reached. Check the internet connection and try again."
    if isinstance(error, CutOff):  # only happens with files, and the same file would fail again
        return "It has too many matches to read at once. Try a photo of only some, such as the final rounds."
    status = getattr(error, "status_code", None)
    if status is None:  # the error didn't come from the API
        return f"Something went wrong ({type(error).__name__}). Try again in a moment."
    if status == 429:
        return "Too many requests, or the app's limit was reached (error 429). Wait a minute and try again."
    if status >= 500:
        return f"The AI service has a problem right now (error {status}). Try again in a moment."
    if status in (401, 403):
        return f"The app's API key was refused (error {status}). Trying again will not help: check the key."
    if status == 402:
        return "The app's AI account has a billing problem (error 402). Trying again will not help."
    if status == 404:
        return "The AI model was not found (error 404). Trying again will not help: check MODEL."
    return f"The AI refused the request (error {status}). Trying again will not help."


def text_of(reply):  # the Messages API has no output_text, so we join the text blocks
    return "".join(block.text for block in reply.content if block.type == "text")


def tokens_of(usage):
    """Returns the tokens that a request used. Claude counts the input in three parts, because each
    one has its own price: the new part, the part it saved in the cache and the part it read from there."""
    return {"input": usage.input_tokens, "cache_write": usage.cache_creation_input_tokens or 0,
            "cache_read": usage.cache_read_input_tokens or 0, "output": usage.output_tokens}


def cost(tokens):
    """Returns the price of a request in US dollars."""
    return sum(count * config.PRICE[part] for part, count in tokens.items()) / 1_000_000


def make_client():
    # tracing.py already records each request, like in class. Without open_telemetry=False the SDK
    # would record it too, and Langfuse would count it twice.
    return anthropic.Anthropic(api_key=config.API_KEY, max_retries=config.MAX_RETRIES, open_telemetry=False)


class ClaudeModel:
    def __init__(self, declarations=()):
        self.client = make_client()
        # Same content as the declarations, but with the key names that Claude uses (Week 11, section 4).
        self.tools = [{"name": d["name"], "description": d["description"], "input_schema": d["parameters"]}
                      for d in declarations]
        self.saved = {}  # reply id -> (the instruction, the conversation up to that reply)
        self.sizes = {}  # reply id -> the tokens of the conversation up to that reply
        self.spent = 0  # what all the requests cost, in US dollars

    def send_text(self, text, previous_id, system):
        # If the id doesn't exist this gives an error, so we never start a new conversation by mistake.
        earlier = self.saved[previous_id][1] if previous_id else []
        content = [{"type": "text", "text": text}]
        # If a tool call has no result, the next request fails with a 400 (Week 11, section 4).
        # So we first answer the calls that are still open, in the same message.
        if earlier and earlier[-1]["role"] == "assistant":
            content = [{"type": "tool_result", "tool_use_id": block.id, "content": NOT_RUN}
                       for block in earlier[-1]["content"] if block.type == "tool_use"] + content
        return self._send(system, [*earlier, {"role": "user", "content": content}])

    def continue_from(self, chat_id, messages):
        """Puts back a saved conversation, so that the next message can continue it. messages is a list of
        (role, text). It has no tool results, because the coach calls the tools again for each answer."""
        self.saved[chat_id] = (None, [
            {"role": role, "content": [anthropic.types.TextBlock(type="text", text=text)]}
            for role, text in messages])

    def send_results(self, results, previous_id):
        """results is a list of (call id, dict returned by run_tool), in the same order as the calls."""
        system, earlier = self.saved[previous_id]
        content = [{"type": "tool_result", "tool_use_id": call_id,
                    "content": json.dumps(result, ensure_ascii=False)}  # the names keep their accents
                   for call_id, result in results]
        return self._send(system, [*earlier, {"role": "user", "content": content}])

    def _send(self, system, messages):
        request = dict(model=config.MODEL, max_tokens=config.MAX_TOKENS, system=system, messages=messages,
                       output_config={"effort": config.EFFORT})
        if self.tools:
            request["tools"] = self.tools
            # The next request starts with all that this one has. The cache makes that part ten times cheaper.
            # Without tools there is only one request, so there is nothing to read again.
            request["cache_control"] = {"type": "ephemeral"}
        with tracing.model_call(config.MODEL, messages[-1]["content"]) as generation:
            reply = self.client.messages.create(**request)
            calls = [Call(block.id, block.name, block.input)
                     for block in reply.content if block.type == "tool_use"]
            tracing.model_result(generation, reply.model, text_of(reply), [c.__dict__ for c in calls],
                                 tokens_of(reply.usage))
        self.sizes[reply.id] = sum(tokens_of(reply.usage).values())
        self.spent += cost(tokens_of(reply.usage))
        if reply.stop_reason != "refusal":  # a refused reply does not stay in the conversation
            messages = [*messages, {"role": "assistant", "content": reply.content}]
        self.saved[reply.id] = (system, messages)
        return Reply(reply.id, text_of(reply), calls, STATUS.get(reply.stop_reason, "incomplete"))


def read_file(data, media_type, question, system, schema, client=None):
    """Sends one photo or PDF with a question and returns the answer as an object of the schema. Raises an
    error if the API fails, and CutOff if the answer doesn't fit in FILE_MAX_TOKENS."""
    kind = "document" if media_type == "application/pdf" else "image"
    content = [
        {"type": kind, "source": {"type": "base64", "media_type": media_type,
                                  "data": base64.standard_b64encode(data).decode()}},
        {"type": "text", "text": question},
    ]
    return _parse(content, f"[{kind}, {len(data)} bytes]", system, schema, client)


def write(text, system, schema, client=None):
    """Sends a text and returns the answer as an object of the schema. It raises the same errors as
    read_file()."""
    return _parse(text, text, system, schema, client)


def _parse(content, sent, system, schema, client):
    """One request with an answer that follows a schema. `sent` is what the trace records of it."""
    client = client or make_client()
    with tracing.model_call(config.MODEL, sent) as generation:
        try:
            reply = client.messages.parse(model=config.MODEL, max_tokens=config.FILE_MAX_TOKENS,
                                          system=system, output_format=schema,
                                          output_config={"effort": config.EFFORT},
                                          messages=[{"role": "user", "content": content}])
        except ValidationError as error:
            if error.errors()[0]["type"] != "json_invalid":
                raise
            raise CutOff("The JSON stops before its end.") from None  # cut off in the answer
        tracing.model_result(generation, reply.model, "", [], tokens_of(reply.usage))
    if reply.parsed_output is None and reply.stop_reason == "max_tokens":  # stopped while still thinking
        raise CutOff("The limit was reached before the answer.")
    if reply.parsed_output is None:
        raise ValueError(f"No answer came back (stop reason: {reply.stop_reason}).")
    return reply.parsed_output


def talk(model):
    # From Week 11, section 8. The second message only works if the model remembers the first.
    previous = None
    for text in ["My name is Ana.", "What is my name?"]:
        reply = model.send_text(text, previous, system="Answer in one short sentence.")
        previous = reply.id
        print(reply.text)


if __name__ == "__main__":
    # To test it (needs ANTHROPIC_API_KEY in .env):  uv run python -m padelbuddy.llm
    talk(ClaudeModel())
