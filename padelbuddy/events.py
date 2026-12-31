"""
Puts the saved results together as tournaments and leagues, for the Results page. A result is saved once for
each player, so here we join the copies of a match, find the results of the same event, and get from them
the table of each group and the knockout draw. Nothing here is saved, and no AI is used. It is all counted
from the scores.

The kind of event is chosen by the user when they save a sheet, and guess_kind() gives the first suggestion.
It also says what the results saved before we had kinds are.
"""
import datetime
import re

from padelbuddy import names, results_page

KINDS = ["tournament", "league", "match"]
# Results with the same name can be from two editions. After this many days without a match, it is a new one.
DAYS_APART = {"tournament": 7, "league": 120}

LEAGUE = r"\b(league|liga|campeonato|championship)\b"
TOURNAMENT = r"\b(tournament|torneio|open|cup|taca|trophy|trofeu|masters)\b"
GROUP = r"\b(group|grupo|pool|serie)\b"
MATCHDAY = r"\b(jornada|matchday|round|ronda|week|semana)\s*\d+\b"
THIRD = r"\b(third|3rd|terceiro)\b|\b3\s*\.?\s*[oº]"
# The rounds of a knockout draw, from the first to the final, in English and in Portuguese.
STAGES = {
    "Round of 32": r"1/16|round of 32|\br32\b|\bavos",
    "Round of 16": r"1/8|round of 16|\br16\b|oitavos",
    "Quarter-finals": r"1/4|quarter|\bquartos\b|\bqf",
    "Semi-finals": r"1/2|semi|\bmeias?\b|\bsf",
    "Final": r"\bfinal\b|^f$",
}


def stage(round_name):
    """'Meia-final' -> 'Semi-finals'. Returns None if it is not a round of a knockout draw."""
    text = names.simple(round_name or "")
    if re.search(THIRD, text):
        return "Third place"
    for name, words in STAGES.items():
        if re.search(words, text):
            return name
    return None


def group(round_name):
    """Returns the name of the group, or "" if the round is something else, such as a matchday."""
    return round_name.strip() if re.search(GROUP, names.simple(round_name or "")) else ""


def guess_kind(event, rounds):
    """Guesses the kind from the name of the event, and if it doesn't say, from the rounds, with one for each
    match. A single match is a normal match, even if the scoreboard says that it was a final."""
    name = names.simple(event or "")
    if re.search(LEAGUE, name):
        return "league"
    if re.search(TOURNAMENT, name):
        return "tournament"
    if len(rounds) < 2:
        return "match"
    if any(stage(name) for name in rounds):
        return "tournament"
    return "league" if any(group(name) for name in rounds) else "match"


def without_matchday(event):
    """'Liga de Outono - Jornada 4' -> 'Liga de Outono', so that every matchday is in the same league."""
    return re.sub(MATCHDAY, "", event or "", flags=re.IGNORECASE).strip(" -–,:()")


def make_match(row):
    """Turns a saved row into a match, with the row's pair first."""
    first, second = results_page.pairs(row)
    sets = [[int(games) for games in score.split("-")] for score in row["score"].split()]
    matchday = re.search(MATCHDAY, row.get("event") or "", re.IGNORECASE)
    return {"pairs": [first, second], "sets": sets, "winner": 0 if row["won"] else 1, "date": row["date"],
            "round": row.get("round") or (matchday.group() if matchday else ""), "ids": [row["id"]]}


def join_copies(rows):
    """Returns each match once. The rows come in the order they were saved, so the first copy has the pairs
    in the order of the sheet."""
    matches = {}
    for row in rows:
        match = make_match(row)
        score = [tuple(games) for games in match["sets"]]
        other_score = [(b, a) for a, b in score]
        mine, theirs = [sorted(pair) for pair in match["pairs"]]
        # The copies of the other pair have everything the other way round, and get the same key.
        key = str((match["date"], sorted([(mine, score), (theirs, other_score)])))
        if key in matches:
            matches[key]["ids"].append(row["id"])
        else:
            matches[key] = match
    return list(matches.values())


def count(matches, wanted):
    """Counts the matches, sets and games of a pair or of a player. wanted is a list with one or two
    names."""
    total = {"names": wanted, "played": 0, "won": 0, "lost": 0, "sets_won": 0, "sets_lost": 0, "games": 0}
    for match in matches:
        for side, pair in enumerate(match["pairs"]):
            if not set(wanted) <= set(pair):
                continue
            total["played"] += 1
            total["won" if match["winner"] == side else "lost"] += 1
            for score in match["sets"]:
                mine, theirs = score[side], score[1 - side]
                total["sets_won" if mine > theirs else "sets_lost"] += 1
                if max(score) >= 10:  # a super tie-break counts as one game
                    total["games"] += 1 if mine > theirs else -1
                else:
                    total["games"] += mine - theirs
    return total


def table(matches):
    """Returns the table of a group, by matches won, then sets and then games. If somebody changes partner,
    as in some leagues, the table is by player and not by pair."""
    sides = []
    for match in matches:
        for pair in match["pairs"]:
            if sorted(pair) not in sides:
                sides.append(sorted(pair))
    players = sorted({name for pair in sides for name in pair})
    if sum(len(pair) for pair in sides) > len(players):  # somebody is in two pairs
        sides = [[name] for name in players]
    rows = [count(matches, side) for side in sides]
    return sorted(rows, key=lambda row: (-row["won"], row["sets_lost"] - row["sets_won"], -row["games"]))


def feeder(matches, pair):
    """Returns the match that this pair won to get to the next round, or None if it was not saved."""
    for match in matches:
        if sorted(match["pairs"][match["winner"]]) == sorted(pair):
            return match
    return None


def knockout(matches):
    """Returns the knockout draw, with one column for each round. We start at the final and go back, so that
    each match is next to the one its winner played after it. joined says if every match found its place, and
    then the page can draw the lines."""
    order = list(STAGES)
    columns = [{"name": name, "matches": [match for match in matches if stage(match["round"]) == name]}
               for name in order]
    columns = [column for column in columns if column["matches"]]
    placed = columns[-1:]
    for column in reversed(columns[:-1]):
        after, left, places = placed[0], list(column["matches"]), []
        for match in after["matches"]:
            for pair in match["pairs"] if match else [[], []]:
                before = feeder(left, pair)
                places.append(before)  # None is an empty place, for a pair that didn't play this round
                if before:
                    left.remove(before)
        next_to = order.index(after["name"]) - order.index(column["name"]) == 1
        if left or not next_to or places.count(None) > len(places) / 2:
            return {"joined": False, "columns": columns}
        placed.insert(0, {"name": column["name"], "matches": places})
    return {"joined": True, "columns": placed}


def make_event(kind, name, rows):
    matches = join_copies(rows)
    in_groups = [match for match in matches if stage(match["round"]) is None]
    groups = [{"name": label, "matches": [match for match in in_groups if group(match["round"]) == label]}
              for label in sorted({group(match["round"]) for match in in_groups})]
    for one in groups:
        one["table"] = table(one["matches"])
    finals = [match for match in matches if stage(match["round"]) == "Final"]
    champions = None
    if len(finals) == 1:  # with two categories on the same sheet there is more than one final
        champions = count(matches, finals[0]["pairs"][finals[0]["winner"]])
    return {"kind": kind, "name": name, "ids": [row["id"] for row in rows], "champions": champions,
            "from": min(row["date"] for row in rows), "to": max(row["date"] for row in rows),
            "players": sorted({player for match in matches for pair in match["pairs"] for player in pair}),
            "matches": len(matches), "groups": groups, "knockout": knockout(matches),
            "third": [match for match in matches if stage(match["round"]) == "Third place"]}


def make_events(rows):
    """Returns the tournaments and leagues in the saved results, the most recent first. The results that are
    in none of them are normal matches."""
    same_name, guesses = {}, {}  # to guess the kind of the results saved without one
    for row in rows:
        same_name.setdefault(row.get("event"), []).append(row)
    for name, copies in same_name.items():
        guesses[name] = guess_kind(name, [match["round"] for match in join_copies(copies)])
    found, latest = [], {}  # latest has the last edition of each event
    for row in sorted(rows, key=lambda row: (row["date"], row["id"])):
        kind = row.get("type") or guesses[row.get("event")]
        if kind == "match":
            continue
        name = without_matchday(row.get("event")) if kind == "league" else row.get("event") or ""
        key, day = (kind, names.simple(name)), datetime.date.fromisoformat(row["date"])
        if key not in latest or (day - latest[key]["day"]).days > DAYS_APART[kind]:
            latest[key] = {"kind": kind, "name": name, "rows": []}
            found.append(latest[key])
        latest[key]["day"] = day
        latest[key]["rows"].append(row)
    events = [make_event(one["kind"], one["name"], sorted(one["rows"], key=lambda row: row["id"]))
              for one in found]
    return sorted(events, key=lambda event: event["to"], reverse=True)


def find(events, ids):
    """Returns the event that has most of these results, or None. We look for it by its results because a
    correction can change its name or its date."""
    best = max(events, key=lambda event: len(set(event["ids"]) & set(ids)), default=None)
    return best if best and set(best["ids"]) & set(ids) else None


def card(event):
    """What the list of events shows of one."""
    return {name: event[name] for name in ["kind", "name", "ids", "champions", "from", "to", "matches",
                                           "players"]}
