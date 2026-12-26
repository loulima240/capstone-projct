"""What the tests share. No test reaches the network: the traces stay in memory."""
import os

import pytest
from langfuse import Langfuse
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from padelbuddy import config

# The process's one Langfuse client, made before any test, keeps every trace in MEMORY.
# setup(), which the page and the terminal run, asks for the same key, so it gets this client.
os.environ.pop("LANGFUSE_TRACING_ENABLED", None)
MEMORY = InMemorySpanExporter()
LANGFUSE = Langfuse(public_key="pk-lf-test", secret_key="sk-lf-test", span_exporter=MEMORY)
config.LANGFUSE_PUBLIC_KEY = "pk-lf-test"


@pytest.fixture
def spans():
    """spans() returns the spans this test recorded, as the Langfuse SDK would send them."""
    LANGFUSE.flush()
    MEMORY.clear()

    def recorded():
        LANGFUSE.flush()  # the SDK sends in batches
        return MEMORY.get_finished_spans()

    return recorded
