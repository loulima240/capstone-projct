"""What the tests share. No test uses the network, because the traces stay in memory."""
import os

import pytest
from langfuse import Langfuse
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from padelbuddy import config, scope

# We create the Langfuse client before the tests, and it keeps the traces in MEMORY. When the page or the
# terminal calls setup(), it uses the same key and gets this same client.
os.environ.pop("LANGFUSE_TRACING_ENABLED", None)
MEMORY = InMemorySpanExporter()
LANGFUSE = Langfuse(public_key="pk-lf-test", secret_key="sk-lf-test", span_exporter=MEMORY)
config.LANGFUSE_PUBLIC_KEY = "pk-lf-test"


@pytest.fixture(autouse=True)
def on_topic(monkeypatch):
    """Every answer is about padel, unless the test says something else, so no test calls the real model."""
    monkeypatch.setattr(scope, "check", lambda text: scope.Check(gives="", off_topic=False, danger=False))


@pytest.fixture
def spans():
    """Returns the spans that this test recorded, as the Langfuse SDK would send them."""
    LANGFUSE.flush()
    MEMORY.clear()

    def recorded():
        LANGFUSE.flush()  # the SDK sends in batches
        return MEMORY.get_finished_spans()

    return recorded
