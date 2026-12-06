"""
Central configuration.

Everything you change often lives here, not scattered across the code.
This is the only module that reads the environment: the rest of the program
imports the names below.
"""
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

# Explicit path: without it, load_dotenv also searches parent folders and may
# pick up a .env that is not yours, hiding the error.
load_dotenv(ROOT / ".env")

# Model responses can contain any character. Without this, an emoji in a
# reply crashes the script on a Windows console.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

# The SDK logs every request at INFO. That is noise, so keep only warnings.
logging.getLogger("anthropic").setLevel(logging.WARNING)

# ---------------------------------------------------------------- model

API_KEY = os.getenv("ANTHROPIC_API_KEY")

# A fixed model id, changed here and nowhere else. The classes use Gemini;
# this project uses the Anthropic API.
MODEL = "claude-sonnet-5-5"

TEMPERATURE = 0.7
MAX_TOKENS = 1024
MAX_RETRIES = 2

# ---------------------------------------------------------------- app

APP_NAME = "HouseAssistant"

# Where the JSON-file store keeps the records when MONGODB_URI is not set.
DATA_DIR = ROOT / "data"
