"""
What the Results page does. It gets the matches from a photo that was read, saves them for everyone on it
or for one player, and corrects or deletes saved ones. The person who uploads a photo doesn't have to be
on it. It also saves the result that a player writes after a Club game. Every score is checked here with
schemas.check, whatever the page sends.
A match is saved once for each of its players, from their side, and same_match() finds the other copies.
"""
import datetime

from padelbuddy import config, names, schemas, store

FIELDS = ["player", "date", "event", "round", "partner", "opponents", "score"]  # what the user can correct
EVERYONE = "*"  # used instead of a name, for the matches of everybody on the photo


def score_text(match, mine):
    """Returns the score from the user's side, with their games first in each set."""
    pairs = [(s.team_1, s.team_2) if mine == "team_1" else (s.team_2, s.team_1) for s in match.sets]
    return " ".join(f"{a}-{b}" for a, b in pairs)


def split_names(text):
    """'Eva, Tom' -> ['Eva', 'Tom']"""
    return [name.strip() for name in text.split(",") if name.strip()]


def names_on(photo):
    return sorted({name for match in photo.matches for name in match.team_1 + match.team_2})


def my_matches(photo, me):
    """Returns the matches of the photo where the user played, from their side. A sheet also has other
    people's."""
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
    """Returns every match of the photo as printed, with the first pair in "partner" and the second in
    "opponents"."""
    return [{"round": match.round or "", "partner": ", ".join(match.team_1),
             "opponents": ", ".join(match.team_2), "score": score_text(match, "team_1")}
            for match in photo.matches]


def checked(row, pair):
    """Turns a row that the user edited back into a Match, and returns it with its problems. `pair` is
    team_1."""
    try:
        sets = [schemas.SetScore(team_1=int(a), team_2=int(b))
                for a, b in (games.split("-") for games in row["score"].split())]
    except ValueError:
        return None, ["the score must look like 6-4 3-6 10-8"]
    match = schemas.Match(team_1=pair, team_2=split_names(row["opponents"]),
                          sets=sets, winner="not shown")
    return match, schemas.check(match)


def day_problem(text):
    """Returns what is wrong with a date from the page, or None."""
    try:
        date = datetime.date.fromisoformat(text)
    except ValueError:
        return "the date is not valid"
    return "the date is in the future" if date > datetime.date.today() else None


def too_long(*texts):
    """Returns a list of problems if one of the texts to save is too long."""
    if any(len(text or "") > config.MAX_TEXT for text in texts):
        return [f"a text is too long: at most {config.MAX_TEXT} letters"]
    return []


def other_side(score):
    """'6-4 3-6' -> '4-6 6-3'"""
    return " ".join("-".join(reversed(games.split("-"))) for games in score.split())


def pairs(row):
    """Returns the two pairs of a saved row, first the player's own (with the name on the photo) and then
    the opponents."""
    return [row.get("name") or row["player"], *split_names(row["partner"])], split_names(row["opponents"])


def same_match(row, other):
    """Checks if two saved rows are the same match, seen by any two of its players. The day, the pairs and
    the score have to be the same."""
    mine, theirs = [sorted(pair) for pair in pairs(row)]
    first, second = [sorted(pair) for pair in pairs(other)]
    score = " ".join(other["score"].split())
    return row["date"] == other["date"] and (" ".join(row["score"].split()), mine, theirs) in [
        (score, first, second), (other_side(score), second, first)]


def add_new(ready, visit):
    """Saves each row, unless its player already has that match, so the same photo twice adds nothing.
    visit has the ids of the results saved in this visit, and the new ones are added to it."""
    results = store.make_results()
    saved = results.all_results()
    for row in ready:
        if not any(old["player"] == row["player"] and same_match(old, row) for old in saved):
            row = results.add_result(row)
            saved.append(row)
            visit.append(row["id"])


def save(photo, me, player, date, rows, visit, taken=None, kind="match"):
    """Saves the user's matches. Returns the problems, and if there are any, nothing is saved. For a new
    player, taken has the names that already exist. For the others it is None. kind is one of
    events.KINDS."""
    player = player.strip()
    problems = too_long(player, me, photo.event, *(text for row in rows for text in row.values()))
    if problem := day_problem(date):
        problems.append(problem)
    if not player:
        problems.append("write your name, to find your results next time")
    if taken is not None and names.simple(player) in [names.simple(name) for name in taken]:
        # 'marco pires' is the same person as 'Marco Pires'
        problems.append(f"{player} is already in the list: pick it there to add to those results")
    if taken is not None and player.endswith(("...", "…")):  # only a new name has to be complete
        problems.append("the name looks cut off: write it in full, so you and the coach can find it later")
    ready = []
    for row in rows:
        match, found = checked(row, [me, *split_names(row["partner"])])
        problems += [f"{row['score']}: {problem}" for problem in found]
        if not found:
            ready.append({"player": player, "name": me, "type": kind, "event": photo.event, "date": date,
                          "round": row["round"], "partner": row["partner"], "opponents": row["opponents"],
                          "score": row["score"], "won": schemas.match_winner(match) == "team_1"})
    if not problems:
        add_new(ready, visit)
    return problems


def for_each_player(first, second, score, won, fields):
    """Returns one row for each of the four players of a match, from their side. first and second are the
    names of the pairs, and won says if the first one won."""
    ready = []
    for pair, others, their_score, pair_won in [(first, second, score, won),
                                                (second, first, other_side(score), not won)]:
        for name in pair:
            ready.append({"player": names.code(name), "name": name, **fields,
                          "partner": ", ".join(n for n in pair if n != name),
                          "opponents": ", ".join(others), "score": their_score, "won": pair_won})
    return ready


def save_everyone(photo, date, rows, visit, kind="match"):
    """Saves each match once for each of its four players, from their side. Returns the problems, and if
    there are any, nothing is saved. A name from the games data goes to that player, and any other name is
    a new player."""
    problems = too_long(photo.event, *(text for row in rows for text in row.values()))
    if problem := day_problem(date):
        problems.append(problem)
    ready = []
    for row in rows:
        first, second = split_names(row["partner"]), split_names(row["opponents"])
        match, found = checked(row, first)
        found += [f"{name} looks cut off: write it in full" for name in first + second
                  if name.endswith(("...", "…"))]
        problems += [f"{row['score']}: {problem}" for problem in found]
        if found:
            continue
        won = schemas.match_winner(match) == "team_1"
        ready += for_each_player(first, second, row["score"], won,
                                 {"type": kind, "event": photo.event, "date": date, "round": row["round"]})
    if not problems:
        add_new(ready, visit)
    return problems


def save_club_game(game, seats, score):
    """Saves the result that a player wrote after a Club game, once for each of the four players. seats
    has their codes, with the pair of who wrote it first. Returns the problems, and if there are any,
    nothing is saved."""
    called = {names.name(player).replace(",", " "): player for player in seats}  # commas separate names
    first, second = list(called)[:2], list(called)[2:]
    match, problems = checked({"score": score, "opponents": ", ".join(second)}, first)
    if problems:
        return problems
    if not store.make_club().finish_game(game["id"], seats):
        return ["another player already wrote this result, and you can correct it in Results"]
    # The place was written by a user and the coach reads the results, so we don't save it here.
    fields = {"event": "Club game", "date": game["day"], "round": "", "game": game["id"]}
    ready = for_each_player(first, second, score, schemas.match_winner(match) == "team_1", fields)
    add_new([{**row, "player": called[row["name"]]} for row in ready], [])
    return []


def not_theirs(row, owner, visit=()):
    """Returns why the visitor can't change or delete a saved result, or None if they can. owner is the
    player of the account that is signed in, or None. visit has the ids of the results saved in this
    visit, for someone who saves a photo they are not on."""
    if row is None:
        return "this result is no longer saved"
    if row["player"] != owner and row["id"] not in visit:
        return (f"only {names.name(row['player'])}, signed in, can change or delete this result, "
                "or who saved it, in the same visit")
    return None


def delete(result_id, owner, visit=()):
    """Deletes one saved result of the owner, or of this visit. Returns the problems, and if there are
    any, nothing is deleted."""
    results = store.make_results()
    row = next((row for row in results.all_results() if row["id"] == result_id), None)
    if problem := not_theirs(row, owner, visit):
        return [problem]
    results.delete_result(result_id)
    return []


def new_names(before, after):
    """Returns {old name: new name} for the players of one match. A name that is in both lists stays the
    same, in any order."""
    gone = [name for name in before if name not in after]
    come = [name for name in after if name not in before]
    return {**{name: name for name in before}, **dict(zip(gone, come, strict=False))}


def correct(result_id, fields, owner, visit=()):
    """Changes one saved result, and the same match for its other players, from their side. Someone who is
    not the owner, but saved it in this visit, only changes the ones they also saved. Returns the
    problems, and if there are any, nothing is changed."""
    results = store.make_results()
    saved = results.all_results()
    old = next((row for row in saved if row["id"] == result_id), None)
    if problem := not_theirs(old, owner, visit):
        return [problem]
    new = {name: str(fields.get(name) or "").strip() for name in FIELDS}
    new["player"] = names.code(new["player"])  # for a player with a code, the page shows the name
    old_mine, old_theirs = pairs(old)
    mine, theirs = [old_mine[0], *split_names(new["partner"])], split_names(new["opponents"])
    match, problems = checked(new, mine)
    problems += too_long(*new.values())
    if problem := day_problem(new["date"]):
        problems.append(problem)
    if not new["player"]:
        problems.append("the player's name is empty")
    if problems:
        return problems
    won = schemas.match_winner(match) == "team_1"  # we get the winner from the score
    changes = {**new_names(old_mine, mine), **new_names(old_theirs, theirs)}
    results.update_result(result_id, {**new, "won": won})
    for row in saved:
        if row["id"] == result_id or not same_match(row, old):
            continue
        if old["player"] != owner and row["id"] not in visit:  # it was saved before this visit
            continue
        name = pairs(row)[0][0]
        together, now = name in old_mine, changes[name]  # together: same side as the corrected row
        pair, others = (mine, theirs) if together else (theirs, mine)
        results.update_result(row["id"], {
            "player": row["player"] if now == name else names.code(now), "name": now,
            "event": new["event"], "date": new["date"], "round": new["round"],
            "partner": ", ".join(n for n in pair if n != now), "opponents": ", ".join(others),
            "score": new["score"] if together else other_side(new["score"]),
            "won": won if together else not won})
    return []
