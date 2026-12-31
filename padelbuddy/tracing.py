"""
Tracing with Langfuse. This is the only module that imports its SDK. It follows Week 7 and the
professor's tracing.py:
- there is one trace per message. The agent turn is the root, and the model and tool calls are inside it;
- if a turn ends without an answer or a tool fails, it is marked ERROR with a short name;
- what the user wrote is only recorded with TRACE_CONTENT=true (it is off for real users).
"""
import contextlib

from langfuse import Langfuse, get_client, propagate_attributes

from padelbuddy import config


def setup():
    """Creates the Langfuse client when the app starts. After this, get_client() always returns it."""
    Langfuse(
        # Without keys we send "none", because an empty key gives a warning on every get_client().
        public_key=config.LANGFUSE_PUBLIC_KEY or "none",
        secret_key=config.LANGFUSE_SECRET_KEY or "none",
        base_url=config.LANGFUSE_BASE_URL,
        environment=config.LANGFUSE_ENVIRONMENT,
        tracing_enabled=config.TRACING,
    )


def _content(value):
    return value if config.TRACE_CONTENT else None  # with None, the SDK leaves the field out


@contextlib.contextmanager
def _observe(**fields):
    """One step of a trace. If there is an exception we only record its type, and raise it again after the
    step is closed. The SDK would also record the message, which can have what the user wrote."""
    failed = None
    with get_client().start_as_current_observation(**fields) as step:
        try:
            yield step
        except Exception as error:
            step.update(level="ERROR", status_message=type(error).__name__)
            failed = error
    if failed:
        raise failed


@contextlib.contextmanager
def agent_turn(message, conversation_id=None, name="padelbuddy_coach"):
    """The root of the trace of one message, or of one file."""
    with (
        _observe(as_type="agent", name=name, input=_content(message)) as turn,
        propagate_attributes(session_id=conversation_id),  # for this step and the ones inside it
    ):
        yield turn


def end_turn(turn, outcome, rounds, reply, cost=None):
    """Records how the turn ended and what its requests cost, in US dollars. Anything
    that is not an answer is ERROR, so we can filter by level."""
    failed = outcome not in (None, "answer")  # None is an exception, already recorded
    turn.update(output=_content(reply or ""), metadata={"outcome": outcome, "rounds": rounds, "cost": cost},
                level="ERROR" if failed else None, status_message=outcome if failed else None)


def removed(turn, count):
    """Records how many findings of a match report failed the check."""
    turn.update(metadata={"removed": count})


def model_call(model, sent):
    """One request to the model, recorded as a generation."""
    return _observe(as_type="generation", name="messages.create", model=model, input=_content(sent))


def model_result(generation, model, text, calls, tokens):
    """Records the model that answered and the tokens we pay for. Langfuse uses them to calculate the
    cost, and knows the two parts of the cache by the names that Claude gives them."""
    output = {"text": text, "calls": calls} if calls else text
    generation.update(model=model, output=_content(output),
                      usage_details={"input": tokens["input"], "output": tokens["output"],
                                     "cache_creation_input_tokens": tokens["cache_write"],
                                     "cache_read_input_tokens": tokens["cache_read"]})


def tool_call(name, call_id, arguments):
    return _observe(as_type="tool", name=name, input=_content(arguments), metadata={"call_id": call_id})


def tool_result(span, result):
    span.update(output=_content(result))


def tool_failed(kind):
    """Marks the tool that is running as failed, with a short fixed name such as unknown_tool."""
    get_client().update_current_span(level="ERROR", status_message=kind)


def confirmation(question, approved):
    """Records the user's answer to a tool's question. A "no" is a normal result and not an error."""
    answer = "waiting" if approved is None else "approved" if approved else "declined"
    get_client().update_current_span(metadata={"confirmation": answer, "question": _content(question)})
