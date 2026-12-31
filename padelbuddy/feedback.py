"""
Saves what people report about the site, such as something broken or an idea. Anybody can write, with or
without an account, and we don't save who wrote it. The reports never appear on the site, only the team
reads them.
"""
import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, ValidationError

from padelbuddy import store

WHOLE = "The whole site"
PLACES = (WHOLE, "Home", "Players", "Matches", "Club", "Coach", "Results", "Profile", "Welcome", "Start",
          "Friend", "About", "Privacy", "Terms", "Agree",
          "Points")
MAX = 2000  # maximum letters in one report
WORDS = {"kind": "Say if it is a problem or an idea.", "place": "Choose the page from the list.",
         "text": f"Write between 5 and {MAX} letters."}


class Report(BaseModel):
    kind: Literal["problem", "idea"]
    place: Literal[PLACES]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=MAX)]


def send(fields):
    """Saves a report. Returns a message for the page if something is wrong, or None."""
    try:
        report = Report(**fields)
    except ValidationError as error:
        return WORDS[error.errors()[0]["loc"][0]]
    now = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    store.make_feedback().add({**report.model_dump(), "at": now})
    return None


if __name__ == "__main__":
    # To read the reports, newest first:  uv run python -m padelbuddy.feedback
    for row in reversed(store.make_feedback().all()):
        print(f"{row['at'][:16]}  {row['kind']}  {row['place']}\n  {row['text']}\n")
