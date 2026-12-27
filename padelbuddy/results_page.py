"""
What the Results page does: the user's matches in a photo that was read, saving them, and correcting or
deleting saved ones. Every score is checked here by schemas.check, whatever the page sends.
"""
import datetime

from padelbuddy import names as players
from padelbuddy import schemas, store

FIELDS = ["player", "date", "event", "round", "partner", "opponents", "score"]  # what the user can correct


def score_text(match, mine):
    """The score from the user's side: their games first in each set."""
    pairs = [(s.team_1, s.team_2) if mine == "team_1" else (s.team_2, s.team_1) for s in match.sets]
    return " ".join(f"{a}-{b}" for a, b in pairs)


def names(text):
    """'Eva, Tom' -> ['Eva', 'Tom']"""
    return [name.strip() for name in text.split(",") if name.strip()]


def names_on(photo):
    return sorted({name for match in photo.matches for name in match.team_1 + match.team_2})


def my_matches(photo, me):
    """The photo's matches where the user played, from their side. A sheet holds other people's too."""
    rows = []
    for match in photo.matches:
        if me not in match.team_1 + match.team_2:
            continue
        mine, theirs = ("team_1", "team_2") if me in match.team_1 else ("team_2", "team_1")
        rows.append({"round": match.round or "", "partner": ", ".join(
            n for n in getattr(match, mine) if n != me), "opponents": ", ".join(getattr(match, theirs)),
            "score": score_text(match, mine)})
    return rows


def checked(row, me):
    """The row as the user left it, back into a Match (the user's pair as team_1), and its problems."""
    try:
        sets = [schemas.SetScore(team_1=int(a), team_2=int(b))
                for a, b in (games.split("-") for games in row["score"].split())]
    except ValueError:
        return None, ["the score must look like 6-4 3-6 10-8"]
    match = schemas.Match(team_1=[me, *names(row["partner"])], team_2=names(row["opponents"]),
                          sets=sets, winner="not shown")
    return match, schemas.check(match)


def day_problem(text):
    """What is wrong with a date the page sent, or None."""
    try:
        date = datetime.date.fromisoformat(text)
    except ValueError:
        return "the date is not valid"
    return "the date is in the future" if date > datetime.date.today() else None


def save(photo, me, player, date, rows, taken=None):
    """Save the user's matches. Returns the problems: with any, nothing is saved.
    taken: for a new player, the names that already exist; None for one of those."""
    player = player.strip()
    problems = [problem] if (problem := day_problem(date)) else []
    if not player:
        problems.append("write your name, to find your results next time")
    if taken is not None and player in taken:
        problems.append(f"{player} is already in the list: pick it there to add to those results")
    if taken is not None and player.endswith(("...", "…")):  # only a new name must be written in full
        problems.append("the name looks cut off: write it in full, so you and the coach can find it later")
    ready = []
    for row in rows:
        match, found = checked(row, me)
        problems += [f"{row['score']}: {problem}" for problem in found]
        if not found:
            ready.append({**row, "won": schemas.match_winner(match) == "team_1"})
    if problems:
        return problems
    for row in ready:
        store.make_results().add_result({
            "player": player, "name": me, "event": photo.event, "date": date, "round": row["round"],
            "partner": row["partner"], "opponents": row["opponents"], "score": row["score"],
            "won": row["won"]})
    return []


def correct(result_id, fields):
    """Change one saved result. Returns the problems: with any, nothing is changed."""
    results = store.make_results()
    old = next((row for row in results.all_results() if row["id"] == result_id), None)
    if old is None:
        return ["this result is no longer saved"]
    new = {name: str(fields.get(name) or "").strip() for name in FIELDS}
    new["player"] = players.code(new["player"])  # the page shows the name of a player with a code
    match, problems = checked(new, old.get("name") or old["player"])
    if problem := day_problem(new["date"]):
        problems.append(problem)
    if not new["player"]:
        problems.append("the player's name is empty")
    if not problems:  # who won follows from the score
        results.update_result(result_id, {**new, "won": schemas.match_winner(match) == "team_1"})
    return problems
