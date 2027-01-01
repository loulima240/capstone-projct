"""
Puts everything that the Matches page shows about one match in one dictionary. The totals come from
match_summary.py and the positions from data.py. The page (web/matches.js) only draws it.
"""
import json
import sys
from functools import cache

from padelbuddy import data, features, match_summary


def score(game):
    """Returns the games of each set, team 1 first, like [[6, 4], [3, 6], [7, 5]]. Empty if the data has
    no sets."""
    if "resultado" not in game:
        return []
    return [[int(games) for games in one_set.split("-")] for one_set in game["resultado"].split()]


@cache  # only calculated once, because the games don't change while the app runs
def match_rows(player=None):
    """Returns the list of matches, newest first, for everyone or for one player."""
    return [{"id": game["relatorio"], "date": f"{game['data']:%Y-%m-%d}", "sets": score(game),
             "points": [int(game["pontos_1"]), int(game["pontos_2"])], "winner": int(game["vencedor"]),
             "teams": [game["equipa_1"], game["equipa_2"]]}
            for _, game in match_summary.match_list(player).iterrows()]


def place(row):
    """Returns the club and the court in English, because the data says Clube 3 and Campo 2. Empty if the
    data doesn't have them."""
    words = ", ".join(str(row[column]) for column in ("clube", "campo") if column in row)
    return words.replace("Clube", "Club").replace("Campo", "Court")


def dots(game):
    """Returns where the errors and winners were hit, as [team, x, y] in metres, with each player facing
    the net."""
    shots = data.game_positions(game).dropna(subset=["x", "y"])
    seats = features.table("jogadores").query("relatorio == @game")
    shots = shots.merge(seats[["jogador", "equipa"]], on="jogador")
    return {name: shots.loc[shots[column].eq(True), ["equipa", "x", "y"]].round(2).to_numpy().tolist()
            for name, column in {"errors": "erro", "winners": "winner"}.items()}


def score_before(winners):
    """Returns the score at the start of each point, from the team (1 or 2) that won each one, in order.
    Team 1 comes first. If a winner is None we lose the count, and the score is None from there on."""
    scores, set_number, games, points = [], 1, [0, 0], [0, 0]
    for winner in winners:
        tie_break = games == [6, 6]
        if tie_break:
            shown = f"{points[0]}-{points[1]}"
        elif min(points) >= 3 and points[0] != points[1]:
            shown = "Ad-40" if points[0] > points[1] else "40-Ad"
        else:
            shown = "-".join(["0", "15", "30", "40"][min(won, 3)] for won in points)
        scores.append({"set": set_number, "games": f"{games[0]}-{games[1]}", "points": shown,
                       "side": "right" if sum(points) % 2 == 0 else "left"})  # it changes every point
        if winner is None:
            return scores + [None] * (len(winners) - len(scores))
        points[winner - 1] += 1
        if max(points) >= (7 if tie_break else 4) and abs(points[0] - points[1]) >= 2:
            games[winner - 1] += 1
            points = [0, 0]
            if tie_break or (max(games) >= 6 and abs(games[0] - games[1]) >= 2):
                set_number, games = set_number + 1, [0, 0]
    return scores


def point_winner(shots, order):
    """Returns the team that won the point, 1 or 2, or None if the last shot doesn't say it."""
    last = shots[-1]
    if last["jogador"] not in order or not (last["winner"] or last["erro"]):
        return None
    team = 1 if order.index(last["jogador"]) < 2 else 2
    return team if last["winner"] else 3 - team


def rallies(game):
    """Returns the rallies that ended in a winner or an error, in the order they were played, so that the
    page can replay them. Each one has its number in the match and the score when it started. Each shot is
    [seat, type, x, y]. Seats 0 and 1 are team 1, and x and y are the same as in dots()."""
    order = features.table("jogadores").query("relatorio == @game").sort_values("lugar")["jogador"].tolist()
    table = data.game_positions(game).dropna(subset="rally")
    # A few shots have a zone but not the exact place, so we use the middle of the shots in that zone.
    table = table.fillna(table.groupby("zona")[["x", "y"]].transform("mean"))
    played = {}  # rally -> its shots
    for shot in table.to_dict("records"):
        played.setdefault(shot["rally"], []).append(shot)
    in_order = sorted(played, key=lambda name: int(name.removeprefix("rally")))  # rally2 comes before rally10
    points = [sorted(played[name], key=lambda shot: shot["ordem"]) for name in in_order]
    scores = score_before([point_winner(shots, order) for shots in points])
    chosen = []
    for number, (shots, before) in enumerate(zip(points, scores, strict=True), start=1):
        last = shots[-1]
        complete = all(shot["jogador"] in order and shot["x"] == shot["x"] and shot["y"] == shot["y"]
                       for shot in shots)  # a missing position is NaN, and NaN is not equal to itself
        serve_first = not any(shot["pancada"] == "serve" for shot in shots[1:])
        if complete and serve_first and (last["winner"] or last["erro"]):
            chosen.append({"number": number, "winner": bool(last["winner"]), "score": before, "shots": [
                [order.index(shot["jogador"]), shot["pancada"], round(shot["x"], 2), round(shot["y"], 2)]
                for shot in shots]})
    return chosen


@cache  # only calculated once per match
def page_data(game):
    row = match_summary.match_list().set_index("relatorio").loc[game]
    types = {name: match_summary.match_shot_types(game, column)
             for name, column in {"shots": "pancadas", "errors": "erros", "winners": "winners"}.items()}
    totals = match_summary.match_players(game).fillna(0)  # a player without shots has zeros
    return {
        "id": game,
        "date": f"{row['data']:%Y-%m-%d}",
        "time": f"{row['data']:%H:%M}",
        "place": place(row),
        "teams": [row["equipa_1"], row["equipa_2"]],
        "winner": int(row["vencedor"]),  # 1 or 2, or 0 for a tie
        "sets": score(row),
        "points": [int(row["pontos_1"]), int(row["pontos_2"])],
        "minutes": round(row["minutos"]) if "minutos" in row else None,
        "rallies": int(row["rallies"]) if "rallies" in row else None,
        "types": [{"shot_type": kind, **{name: counts.loc[kind].tolist() for name, counts in types.items()}}
                  for kind in types["shots"].index],  # each number is a pair, team 1 and team 2
        "players": [{"name": p["jogador"], "team": int(p["equipa"]), "metres": round(p["distancia"]),
                     "shots": int(p["pancadas"]), "errors": int(p["erros"]), "winners": int(p["winners"])}
                    for p in totals.to_dict("records")],
        "dots": dots(game),
        "replay": rallies(game),
    }


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.match_page G0984
    print(json.dumps(page_data(sys.argv[1]), indent=1)[:3000])
