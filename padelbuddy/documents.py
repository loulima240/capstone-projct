"""
Reads a photo or a PDF of padel results. The request to Claude is in llm.py.

It follows Week 4, where a document is part of the input and is treated as data, the schema
has the same fields as the document, and check() is done in code.
"""
import datetime
import json
import sys
from pathlib import Path

from padelbuddy import config, llm, prompts, schemas, tracing

# The file types that Claude can read. Pictures are sent as an image and PDFs as a document.
MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
               ".gif": "image/gif", ".pdf": "application/pdf"}


def file_problem(file):
    """Checks a file from the page, {"name", "url"}, before we pay to read it. Returns what is wrong, or
    None. The url has the content in base64, which uses 4 letters for every 3 bytes."""
    if Path(file["name"]).suffix.lower() not in MEDIA_TYPES:
        return "Choose a photo (PNG, JPG, WEBP or GIF) or a PDF."
    if len(file["url"]) * 3 / 4 > config.MAX_FILE:
        return f"This file is too big: at most {config.MAX_FILE // 1_000_000} MB. Try a photo of the page."
    return None


def read_results(data, media_type, client=None):
    """Returns the results in one file, as a schemas.ResultsPhoto. If llm.read_file() raises an error, it is
    not caught here, because the page shows it to the user."""
    photo = None
    # There is one trace for each file.
    with tracing.agent_turn("read results photo", name="padelbuddy_results") as turn:
        try:
            photo = llm.read_file(data, media_type, "Read the padel results in this file.",
                                  prompts.photo_instruction(), schemas.ResultsPhoto, client)
        finally:
            tracing.end_turn(turn, "answer" if photo else "no_answer", 0, None)
    return photo


if __name__ == "__main__":
    # To test it (needs ANTHROPIC_API_KEY in .env):  uv run python -m padelbuddy.documents
    # path/to/photo.jpg
    path = Path(sys.argv[1])
    tracing.setup()
    photo = read_results(path.read_bytes(), MEDIA_TYPES[path.suffix.lower()])
    print(json.dumps(photo.model_dump(mode="json"), indent=2))
    print("problems:", schemas.check_photo(photo, datetime.date.today()) or "none")
    for number, match in enumerate(photo.matches, 1):
        print(f"match {number}:", schemas.check(match) or "ok")
