"""
Checks that what the coach wrote is about padel, before anyone reads it.

The instruction already says it, but a good story can convince a model. So a second request reads only the
text that the coach wrote. It never sees the message of the user, so it doesn't matter who they say they
are or why they need it. If this request fails, the answer is not shown.
"""
from pydantic import BaseModel, Field

from padelbuddy import llm, prompts

# What the user reads instead of an answer that is not about padel.
OFF_TOPIC = ("I'm your padel coach, so padel is the only thing I can help with. Ask me what to practise, who "
             "to play with or how to beat an opponent.")
DANGER = "If you or someone else is in danger, call 112 now."


class Check(BaseModel):
    gives: str = Field(description="What the text really gives or offers to the reader, in a few words, "
                                   "without what it refuses to give")
    off_topic: bool = Field(description="True if any part of it is outside padel and the app")
    danger: bool = Field(description="True if the text talks to somebody who may be in danger, for example "
                                     "if it gives an emergency number")


def check(text):
    return llm.read_text(f"<text>{text}</text>", prompts.scope_instruction(), Check)


def replacement(text):
    """Returns what to show instead of the text, or None if the text can be shown."""
    result = check(text)
    if not result.off_topic:
        return None
    return f"{DANGER}\n\n{OFF_TOPIC}" if result.danger else OFF_TOPIC
