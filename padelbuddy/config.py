"""Settings: the only module that reads the environment. A variable already set wins over .env.

Setting                       Values; default                   What it does
ANTHROPIC_API_KEY             a key; none                       needed to call Claude
MODEL                         a model name; claude-haiku-5-5    the model asked
MONGODB_URI                   a connection string; none         set: the games and the goals
                                                                live in MongoDB, not in data/
LANGFUSE_PUBLIC_KEY           a key; none                       with the secret key: tracing on
LANGFUSE_SECRET_KEY           a key; none                       with the public key: tracing on;
                                                                keep it secret
LANGFUSE_TRACING_ENABLED      true, false; true                 false: no tracing, even with keys
LANGFUSE_BASE_URL             a URL; https://cloud.langfuse.com the Langfuse region or server
LANGFUSE_TRACING_ENVIRONMENT  a name; default                   a tag on every trace, to filter
TRACE_CONTENT                 true, false; false                true: traces hold what the user,
                                                                the model and the tools wrote
EMAIL_ADDRESS                 a Gmail address; none             with its password: the app can email
                                                                a code to who forgot the password
EMAIL_PASSWORD                a Gmail app password; none        keep it secret
Set in code, below: EFFORT, MAX_TOKENS, FILE_MAX_TOKENS, MAX_ROUNDS, MAX_TEXT, MAX_FILE, MAX_RETRIES,
APP_NAME, DATA_DIR, GAMES_FILE, MONGODB_DATABASE.
"""

import logging
import os
import sys
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # the project folder
load_dotenv(ROOT / ".env")  # an explicit path: otherwise it also searches parent folders

# Model replies can contain any character: without this, an emoji crashes a Windows console.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

# The SDK logs every request at INFO: keep only warnings.
logging.getLogger("anthropic").setLevel(logging.WARNING)

# model

API_KEY = os.getenv("ANTHROPIC_API_KEY")
#  Stronger: claude-sonnet-5-5.
MODEL = os.getenv("MODEL") or "claude-haiku-5-5"  # an empty MODEL= line also means the default

EFFORT: Literal["low", "medium", "high"] = "medium"  # how much the model thinks before it answers
MAX_TOKENS = 4096  # room for thinking plus the answer
FILE_MAX_TOKENS = 16000  # the same, to read a file: a draw of 31 matches is a long answer
MAX_ROUNDS = 8  # tool rounds for one message
MAX_TEXT = 20000  # letters in one text of a user: a goal, an event or a message to the coach
MAX_FILE = 10_000_000  # bytes (10 MB) in one photo or PDF: the AI is paid by what it reads
MAX_RETRIES = 2  # the SDK retries 429 and 5xx errors on its own

# app

APP_NAME = "PadelBuddy"
DATA_DIR = ROOT / "data"  # the files, used when MONGODB_URI is not set
GAMES_FILE = DATA_DIR / "padel_games.xlsx"  # the games data
MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DATABASE = "padelbuddy"
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "").replace(" ", "")  # Google shows it in groups of four

# tracing

LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL") or "https://cloud.langfuse.com"
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_TRACING_ENVIRONMENT") or "default"
TRACING = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY) and (
    os.getenv("LANGFUSE_TRACING_ENABLED", "true").lower() != "false"
)
TRACE_CONTENT = os.getenv("TRACE_CONTENT", "false").lower() == "true"