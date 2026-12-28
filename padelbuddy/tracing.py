"""
Tracing with the Langfuse SDK, the only module that imports it. Follows Week 7 and the
professor's tracing.py:
- one trace per message: the agent turn is the root, every model call and tool call nests in it;
- a turn that ends without an answer, and a tool that fails, are marked ERROR with a short name;
- what the user wrote is recorded only with TRACE_CONTENT=true (off for real users).
"""
import contextlib

from langfuse import Langfuse, get_client, propagate_attributes

from padelbuddy import config


def setup():
    """At start: the process's one Langfuse client, which get_client() returns from now on."""
    Langfuse(
        # Stand-in keys when there are none: without a key, every get_client() warns.
        public_key=config.LANGFUSE_PUBLIC_KEY or "none",
        secret_key=config.LANGFUSE_SECRET_KEY or "none",
        base_url=config.LANGFUSE_BASE_URL,
        environment=config.LANGFUSE_ENVIRONMENT,
        tracing_enabled=config.TRACING,
    )


def _content(value):
    return value if config.TRACE_CONTENT else None  # None: the SDK leaves the field out


@contextlib.contextmanager
def _observe(**fields):
    """One step of a trace. An exception is recorded by its type only, and raised again after the step is
    closed: left to itself, the SDK records its message too, which can hold what the user wrote."""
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
def agent_turn(message, conversation_id=None):
    """The root of one message's trace."""
    with (
        _observe(as_type="agent", name="padelbuddy_coach", input=_content(message)) as turn,
        propagate_attributes(session_id=conversation_id),  # this one and every child
    ):
        yield turn


def end_turn(turn, outcome, rounds, reply):
    """How the turn ended. Anything but an answer is ERROR, so a filter on level finds it."""
    failed = outcome not in (None, "answer")  # None: an exception ended it, and it is recorded
    turn.update(output=_content(reply or ""), metadata={"outcome": outcome, "rounds": rounds},
                level="ERROR" if failed else None, status_message=outcome if failed else None)


def model_call(model, sent):
    """One request to the model, as a generation."""
    return _observe(as_type="generation", name="messages.create", model=model, input=_content(sent))


def model_result(generation, model, text, calls, tokens_in, tokens_out):
    """The model that answered and the tokens billed, which Langfuse turns into a cost."""
    output = {"text": text, "calls": calls} if calls else text
    generation.update(model=model, output=_content(output),
                      usage_details={"input": tokens_in, "output": tokens_out})


def tool_call(name, call_id, arguments):
    return _observe(as_type="tool", name=name, input=_content(arguments), metadata={"call_id": call_id})


def tool_result(span, result):
    span.update(output=_content(result))


def tool_failed(kind):
    """Mark the running tool failed, with a short fixed name such as unknown_tool."""
    get_client().update_current_span(level="ERROR", status_message=kind)


def confirmation(question, approved):
    """The user's answer to a tool's question. A "no" is an outcome, not an error."""
    answer = "waiting" if approved is None else "approved" if approved else "declined"
    get_client().update_current_span(metadata={"confirmation": answer, "question": _content(question)})
