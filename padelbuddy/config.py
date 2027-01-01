"""
The settings of the app. No other module reads the environment. If a variable is already set in
the system, it is used instead of the one in .env.

Setting                       Values; default                   What it does
ANTHROPIC_API_KEY             a key; none                       needed to call Claude
MODEL                         a model name; claude-haiku-5-5    the model we use
MONGODB_URI                   a connection string; none         if set, the games and all that
                                                                the users save are in MongoDB and
                                                                not in data/
LANGFUSE_PUBLIC_KEY           a key; none                       turns on tracing, with the secret key
LANGFUSE_SECRET_KEY           a key; none                       turns on tracing, with the public key
                                                                (don't share it)
LANGFUSE_TRACING_ENABLED      true, false; true                 false turns off tracing, even with keys
LANGFUSE_BASE_URL             a URL; https://cloud.langfuse.com the Langfuse region or server
LANGFUSE_TRACING_ENVIRONMENT  a name; default                   a tag on every trace, to filter them
TRACE_CONTENT                 true, false; false                true also saves what the user, the
                                                                model and the tools wrote

These are set in the code below: PRICE, EFFORT, MAX_TOKENS, FILE_MAX_TOKENS, MAX_ROUNDS, CHAT_TOKENS,
MAX_TEXT, MAX_FILE, MAX_RETRIES, APP_NAME, CONTACT, UNTIL, TRACES_UNTIL, DATA_DIR, GAMES_FILE,
MONGODB_DATABASE.
"""

import logging
import os
import sys
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # the project folder
load_dotenv(ROOT / ".env")  # we give the full path, because without it the parent folders are searched too

# Claude can reply with any character, and without this an emoji crashes the Windows console.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

# The SDK logs every request, so we only keep the warnings.
logging.getLogger("anthropic").setLevel(logging.WARNING)

# model

API_KEY = os.getenv("ANTHROPIC_API_KEY")
# A stronger option is claude-sonnet-5-5.
MODEL = os.getenv("MODEL") or "claude-haiku-5-5"  # an empty MODEL= line also uses the default

# US dollars for a million tokens of claude-haiku-5-5, from https://claude.com/pricing on 31 December 2026.
# They are for requests of up to 100,000 tokens. With another MODEL, these prices have to change too.
PRICE = {"input": 0.10, "cache_write": 0.125, "cache_read": 0.01, "output": 0.50}

EFFORT: Literal["low", "medium", "high"] = "medium"  # how much the model thinks before it answers
MAX_TOKENS = 4096  # for the thinking and the answer together
# More tokens to read a file, because a draw with 31 matches gives a long answer.
# The report of a match uses it too.
FILE_MAX_TOKENS = 16000
MAX_ROUNDS = 8  # how many times the model can call tools for one message
# When a conversation with the coach passes this size, its old messages become a summary. The size also
# counts the instruction and the tools, which are about 7,000. We started with 20000, but one conversation
# passed it in the third message (evals/RESULTS.md).
CHAT_TOKENS = 40000
MAX_TEXT = 20000  # maximum letters in a text from a user (a goal, an event or a message to the coach)
MAX_FILE = 10_000_000  # maximum bytes (10 MB) of a photo or PDF, because we pay for what the AI reads
MAX_RETRIES = 2  # the SDK already retries 429 and 5xx errors

# app

APP_NAME = "PadelBuddy"
CONTACT = "20241710@novaims.unl.pt"  # for questions about personal data, in Privacy and Terms
UNTIL = "31 July 2030"  # when everything that people wrote is deleted, at the latest
TRACES_UNTIL = "31 July 2027"  # when the traces in Langfuse are deleted
DATA_DIR = ROOT / "data"  # the folder with the files, used when MONGODB_URI is not set
GAMES_FILE = DATA_DIR / "padel_games.xlsx"  # the games data
MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DATABASE = "padelbuddy"

# tracing

LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL") or "https://cloud.langfuse.com"
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_TRACING_ENVIRONMENT") or "default"
TRACING = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY) and (
    os.getenv("LANGFUSE_TRACING_ENABLED", "true").lower() != "false"
)
TRACE_CONTENT = os.getenv("TRACE_CONTENT", "false").lower() == "true"