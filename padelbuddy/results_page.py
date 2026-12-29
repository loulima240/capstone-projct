"""
What the Results page does: the matches in a photo that was read, saving them for everyone on it or for one
player, and correcting or deleting saved ones. Who uploads a photo does not have to be on it. Every score is
checked here by schemas.check, whatever the page sends.
A match is saved once for each player it belongs to, from their side; same_match() finds the others again.
"""
import datetime

from padelbuddy import config, schemas, store
from padelbuddy import names as players

FIELDS = ["player", "date", "event", "round", "partner", "opponents", "score"]  # what the user can correct
EVERYONE = "*"  # instead of a name: the matches of everybody on the photo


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


def all_matches(photo):
    """Every match of the photo, as printed: the first pair in "partner", the second in "opponents"."""
    return [{"round": match.round or "", "partner": ", ".join(match.team_1),
             "opponents": ", ".join(match.team_2), "score": score_text(match, "team_1")}
            for match in photo.matches]


def checked(row, pair):
    """The row as the user left it, back into a Match (`pair` is team_1), and its problems."""
    try:
        sets = [schemas.SetScore(team_1=int(a), team_2=int(b))
                for a, b in (games.split("-") for games in row["score"].split())]
    except ValueError:
        return None, ["the score must look like 6-4 3-6 10-8"]
    match = schemas.Match(team_1=pair, team_2=names(row["opponents"]),
                          sets=sets, winner="not shown")
    return match, schemas.check(match)


def day_problem(text):
    """What is wrong with a date the page sent, or None."""
    try:
        date = datetime.date.fromisoformat(text)
    except ValueError:
        return "the date is not valid"
    return "the date is in the future" if date > datetime.date.today() else None


def too_long(*texts):
    """What is wrong when one of the texts to save is huge, as a list of problems."""
    if any(len(text or "") > config.MAX_TEXT for text in texts):
        return [f"a text is too long: at most {config.MAX_TEXT} letters"]
    return []


def other_side(score):
    """'6-4 3-6' -> '4-6 6-3'"""
    return " ".join("-".join(reversed(games.split("-"))) for games in score.split())


def pairs(row):
    """The two pairs of a saved row: the player's own, with the name on the photo, and the opponents."""
    return [row.get("name") or row["player"], *names(row["partner"])], names(row["opponents"])


def same_match(row, other):
    """If two saved rows are one match, seen by any two of its players: the same day, pairs and score."""
    mine, theirs = [sorted(pair) for pair in pairs(row)]
    first, second = [sorted(pair) for pair in pairs(other)]
    score = " ".join(other["score"].split())
    return row["date"] == other["date"] and (" ".join(row["score"].split()), mine, theirs) in [
        (score, first, second), (other_side(score), second, first)]


def add_new(ready, visit):
    """Save each row, unless its player already has that match: the same photo again adds nothing.
    visit: the ids of the results saved in this visit. The new ones join it."""
    results = store.make_results()
    saved = results.all_results()
    for row in ready:
        if not any(old["player"] == row["player"] and same_match(old, row) for old in saved):
            row = results.add_result(row)
            saved.append(row)
            visit.append(row["id"])


def save(photo, me, player, date, rows, visit, taken=None):
    """Save the user's matches. Returns the problems: with any, nothing is saved.
    taken: for a new player, the names that already exist; None for one of those."""
    player = player.strip()
    problems = too_long(player, me, photo.event, *(text for row in rows for text in row.values()))
    if problem := day_problem(date):
        problems.append(problem)
    if not player:
        problems.append("write your name, to find your results next time")
    if taken is not None and player in taken:
        problems.append(f"{player} is already in the list: pick it there to add to those results")
    if taken is not None and player.endswith(("...", "…")):  # only a new name must be written in full
        problems.append("the name looks cut off: write it in full, so you and the coach can find it later")
    ready = []
    for row in rows:
        match, found = checked(row, [me, *names(row["partner"])])
        problems += [f"{row['score']}: {problem}" for problem in found]
        if not found:
            ready.append({"player": player, "name": me, "event": photo.event, "date": date,
                          "round": row["round"], "partner": row["partner"], "opponents": row["opponents"],
                          "score": row["score"], "won": schemas.match_winner(match) == "team_1"})
    if not problems:
        add_new(ready, visit)
    return problems


def save_everyone(photo, date, rows, visit):
    """Save each match once for each of its four players, from their side. Returns the problems: with any,
    nothing is saved. A name of the games data goes to that player, and any other name is a new player."""
    problems = too_long(photo.event, *(text for row in rows for text in row.values()))
    if problem := day_problem(date):
        problems.append(problem)
    ready = []
    for row in rows:
        first, second = names(row["partner"]), names(row["opponents"])
        match, found = checked(row, first)
        found += [f"{name} looks cut off: write it in full" for name in first + second
                  if name.endswith(("...", "…"))]
        problems += [f"{row['score']}: {problem}" for problem in found]
        if found:
            continue
        won = schemas.match_winner(match) == "team_1"
        for pair, others, score, pair_won in [(first, second, row["score"], won),
                                              (second, first, other_side(row["score"]), not won)]:
            for name in pair:
                ready.append({"player": players.code(name), "name": name, "event": photo.event, "date": date,
                              "round": row["round"], "partner": ", ".join(n for n in pair if n != name),
                              "opponents": ", ".join(others), "score": score, "won": pair_won})
    if not problems:
        add_new(ready, visit)
    return problems


def not_theirs(row, owner, visit=()):
    """Why the visitor cannot change or delete a saved result, or None if they can.
    owner: the player of the account that is signed in, None if nobody is.
    visit: the ids of the results saved in this visit, for who saves a photo that they are not on."""
    if row is None:
        return "this result is no longer saved"
    if row["player"] != owner and row["id"] not in visit:
        return (f"only {players.name(row['player'])}, signed in, can change or delete this result, "
                "or who saved it, in the same visit")
    return None


def delete(result_id, owner, visit=()):
    """Delete one saved result of the owner, or of this visit. Returns the problems: with any,
    nothing is deleted."""
    results = store.make_results()
    row = next((row for row in results.all_results() if row["id"] == result_id), None)
    if problem := not_theirs(row, owner, visit):
        return [problem]
    results.delete_result(result_id)
    return []


def new_names(before, after):
    """{old name: new name} of the players of one match. A name in both lists stays, in any order."""
    gone = [name for name in before if name not in after]
    come = [name for name in after if name not in before]
    return {**{name: name for name in before}, **dict(zip(gone, come, strict=False))}


def correct(result_id, fields, owner, visit=()):
    """Change one saved result, and the same match for its other players, from their side. Who is not the
    owner of the result, but saved it in this visit, changes only the ones they saved too.
    Returns the problems: with any, nothing is changed."""
    results = store.make_results()
    saved = results.all_results()
    old = next((row for row in saved if row["id"] == result_id), None)
    if problem := not_theirs(old, owner, visit):
        return [problem]
    new = {name: str(fields.get(name) or "").strip() for name in FIELDS}
    new["player"] = players.code(new["player"])  # the page shows the name of a player with a code
    old_mine, old_theirs = pairs(old)
    mine, theirs = [old_mine[0], *names(new["partner"])], names(new["opponents"])
    match, problems = checked(new, mine)
    problems += too_long(*new.values())
    if problem := day_problem(new["date"]):
        problems.append(problem)
    if not new["player"]:
        problems.append("the player's name is empty")
    if problems:
        return problems
    won = schemas.match_winner(match) == "team_1"  # who won follows from the score
    changes = {**new_names(old_mine, mine), **new_names(old_theirs, theirs)}
    results.update_result(result_id, {**new, "won": won})
    for row in saved:
        if row["id"] == result_id or not same_match(row, old):
            continue
        if old["player"] != owner and row["id"] not in visit:  # it was here before the visit
            continue
        name = pairs(row)[0][0]
        together, now = name in old_mine, changes[name]  # together: on the side of the corrected row
        pair, others = (mine, theirs) if together else (theirs, mine)
        results.update_result(row["id"], {
            "player": row["player"] if now == name else players.code(now), "name": now,
            "event": new["event"], "date": new["date"], "round": new["round"],
            "partner": ", ".join(n for n in pair if n != now), "opponents": ", ".join(others),
            "score": new["score"] if together else other_side(new["score"]),
            "won": won if together else not won})
    return []
