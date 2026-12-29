"""
Reads a photo or a PDF of padel results with Claude.

It follows Week 4, where a document is part of the input and is treated as data, the schema
has the same fields as the document, and check() is done in code. The structured output is
from Week 11, section 5 (messages.parse with output_format, and parsed_output).
"""
import base64
import datetime
import json
import sys
from pathlib import Path

import anthropic
from pydantic import ValidationError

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
    """Returns the results in one file, as a schemas.ResultsPhoto. Raises an error if the API fails, and
    llm.CutOff if the answer doesn't fit in FILE_MAX_TOKENS."""
    client = client or anthropic.Anthropic(api_key=config.API_KEY, max_retries=config.MAX_RETRIES,
                                           open_telemetry=False)
    kind = "document" if media_type == "application/pdf" else "image"
    content = [
        {"type": kind, "source": {"type": "base64", "media_type": media_type,
                                  "data": base64.standard_b64encode(data).decode()}},
        {"type": "text", "text": "Read the padel results in this file."},
    ]
    with tracing.agent_turn("read results photo") as turn:  # one trace for each file
        with tracing.model_call(config.MODEL, f"[{kind}, {len(data)} bytes]") as generation:
            try:
                reply = client.messages.parse(model=config.MODEL, max_tokens=config.FILE_MAX_TOKENS,
                                              system=prompts.photo_instruction(),
                                              output_format=schemas.ResultsPhoto,
                                              output_config={"effort": config.EFFORT},
                                              messages=[{"role": "user", "content": content}])
            except ValidationError as error:
                if error.errors()[0]["type"] != "json_invalid":
                    raise
                raise llm.CutOff("The JSON stops before its end.") from None  # cut off in the answer
            tracing.model_result(generation, reply.model, "", [], reply.usage.input_tokens,
                                 reply.usage.output_tokens)
        photo = reply.parsed_output
        tracing.end_turn(turn, "answer" if photo else "no_answer", 0, None)
    if photo is None and reply.stop_reason == "max_tokens":  # stopped while thinking, before any answer
        raise llm.CutOff("The limit was reached before the answer.")
    if photo is None:
        raise ValueError(f"No results came back (stop reason: {reply.stop_reason}).")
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
