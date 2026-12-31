"""
The report of one match, which the AI writes on the Matches page. The AI only chooses what matters:

1. facts() makes the list of the numbers of the match, from match_page.py. The AI gets nothing else.
2. The answer follows a schema (schemas.MatchReport), and each finding says which numbers it used.
3. problem() compares each finding with the list. If something doesn't match, the finding is not shown.

So a wrong number doesn't reach the page. What the code can't check is the meaning of a sentence, such as
"played well". That is why the page shows the numbers under each finding, and says that an AI wrote it.
"""
import json
import re
import sys
from functools import cache

from padelbuddy import llm, match_page, names, prompts, schemas, tracing

PARTS = ("strengths", "errors", "practise")
# The model could also write a number as a word. "one" is not here because it is often not a number.
WORDS = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
         "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "twice": "2"}


class NothingLeft(Exception):
    """Raised when no finding passed the check."""


def facts(game):
    """Returns the numbers of the match that the report can use, as {"Marco Pires: errors": "12"}. Before
    the colon is who the number belongs to, a player or a pair."""
    match = match_page.page_data(game)
    found = {}
    for team, pair in enumerate(match["teams"]):
        found[f"{pair}: points won"] = match["points"][team]
        for row in match["types"]:
            shot = row["shot_type"].replace("_", " ")
            for column in ("shots", "errors", "winners"):
                name = {"serve errors": "double faults", "serve winners": "aces"}.get(
                    f"{shot} {column}", f"{shot} {column}")
                found[f"{pair}: {name}"] = row[column][team]
    for player in match["players"]:
        name = names.name(player["name"])
        for column in ("shots", "errors", "winners"):
            found[f"{name}: {column}"] = player[column]
        if player["shots"]:
            found[f"{name}: errors in every 100 shots"] = f"{player['errors'] / player['shots'] * 100:.1f}"
        found[f"{name}: kilometres run"] = f"{player['metres'] / 1000:.1f}"
    return {name: str(value) for name, value in found.items()}


def numbers_in(text):
    """Returns the numbers in a text, such as {"12", "4.5"}, also the ones written as words."""
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text.lower())  # 1,204 is 1204
    digits = re.findall(r"\b\d+(?:\.\d+)?", text)
    return set(digits) | {WORDS[word] for word in re.findall(r"[a-z]+", text) if word in WORDS}


def problem(finding, known):
    """Returns why a finding can't be shown, or None if all its numbers are right. `known` comes from
    facts()."""
    if not finding.numbers:
        return "it has no number behind it"
    allowed = set()
    for number in finding.numbers:
        if number.name not in known:
            return f"'{number.name}' is not in the numbers of the match"
        right = known[number.name]
        if numbers_in(number.value) != {right}:
            return f"'{number.name}' is {right}, not {number.value}"
        for person in number.name.split(":")[0].split(" & "):
            if person not in finding.text:
                return f"'{number.name}' is used without the name {person}"
        # "errors in every 100 shots" also lets the text say 100
        allowed |= {right} | numbers_in(number.name.split(":")[1])
    if extra := numbers_in(finding.text) - allowed:
        return f"it says {', '.join(sorted(extra))}, and that is not in the numbers it used"
    return None


def checked(report, known):
    """Returns the findings that can be shown, with their numbers, and the reasons why the others can't."""
    shown, reasons = {part: [] for part in PARTS}, []
    for part in PARTS:
        for finding in getattr(report, part):
            if reason := problem(finding, known):
                reasons.append(reason)
            else:  # the values come from our list and not from the model
                shown[part].append({"text": finding.text, "numbers": [
                    [number.name, known[number.name]] for number in finding.numbers]})
    return shown, reasons


@cache  # a match never changes, so we only pay for its report once while the app runs
def write(game, client=None):
    """Returns the report of a match, as {"strengths": [...], "errors": [...], "practise": [...],
    "removed": 1}. If something fails it raises an error, which is not kept, so the user can try again."""
    known, shown, reasons = facts(game), None, []
    with tracing.agent_turn(f"write the report of {game}", name="padelbuddy_match_report") as turn:
        try:
            report = llm.write(json.dumps(known, ensure_ascii=False), prompts.report_instruction(),
                               schemas.MatchReport, client)
            findings, reasons = checked(report, known)
            tracing.removed(turn, len(reasons))
            if not any(findings.values()):
                raise NothingLeft(f"All {len(reasons)} findings failed the check.")
            shown = {**findings, "removed": len(reasons)}
        finally:
            tracing.end_turn(turn, "answer" if shown else "no_answer", 0, "; ".join(reasons))
    return shown


def explain(error):
    """Says in words why there is no report."""
    if isinstance(error, NothingLeft):
        return "The numbers in it did not match the data, so we did not keep it. Try again."
    if isinstance(error, llm.CutOff):
        return "The answer was too long. Try again."
    return llm.explain(error)


if __name__ == "__main__":
    # To test it (needs ANTHROPIC_API_KEY in .env), with one match or with the newest five:
    #   uv run python -m padelbuddy.match_report G0984
    tracing.setup()
    for game in sys.argv[1:] or [row["id"] for row in match_page.match_rows()[:5]]:
        known = facts(game)
        report = llm.write(json.dumps(known, ensure_ascii=False), prompts.report_instruction(),
                           schemas.MatchReport)
        print(f"\n{game}")
        for part in PARTS:
            for finding in getattr(report, part):
                print(f"  {part}: {problem(finding, known) or 'ok'}\n    {finding.text}")
