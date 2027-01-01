"""What the tests share, as in chapter 6 of the Handbook: a fake model, a folder for the saved data and the
traces in memory. No test needs a key or the network."""
import os

import pytest
from langfuse import Langfuse
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from padelbuddy import config

# We create the Langfuse client before the tests, and it keeps the traces in MEMORY. When the page or the
# terminal calls setup(), it uses the same key and gets this same client.
os.environ.pop("LANGFUSE_TRACING_ENABLED", None)
MEMORY = InMemorySpanExporter()
LANGFUSE = Langfuse(public_key="pk-lf-test", secret_key="sk-lf-test", span_exporter=MEMORY)
config.LANGFUSE_PUBLIC_KEY = "pk-lf-test"

# The .env can have the address of the real database, a key and other settings, so we remove them before any
# test runs. This way the tests give the same result with any .env.
config.MONGODB_URI = ""
config.API_KEY = ""
config.TRACE_CONTENT = False

@pytest.fixture
def spans():
    """Returns the spans that this test recorded, as the Langfuse SDK would send them."""
    LANGFUSE.flush()
    MEMORY.clear()

    def recorded():
        LANGFUSE.flush()  # the SDK sends in batches
        return MEMORY.get_finished_spans()

    return recorded

@pytest.fixture
def offline(tmp_path, monkeypatch):
    """Saves the data of the test in its own folder, never in the real database."""
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)

class ScriptedModel:
    """Stands in for the model. It gives the replies we wrote, in order, and keeps what the loop sent."""

    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []
        self.sizes, self.spent = {}, 0

    def send_text(self, text, previous_id, system):
        self.sent.append(("text", text))
        return self.next_reply()

    def send_results(self, results, previous_id):
        self.sent.append(("results", results))
        return self.next_reply()

    def continue_from(self, chat_id, messages):
        self.sent.append(("saved", messages))

    def next_reply(self):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

@pytest.fixture
def script():
    """A test writes script(reply, reply) to get a model that gives those replies."""
    return ScriptedModel
