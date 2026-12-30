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


def rallies(game, count=8):
    """Returns the longest rallies that ended in a winner or an error, in the order they were played, so
    that the page can replay them. Each shot is [seat, type, x, y]. Seats 0 and 1 are team 1, and x and y
    are the same as in dots()."""
    order = features.table("jogadores").query("relatorio == @game").sort_values("lugar")["jogador"].tolist()
    played = {}  # rally -> its shots
    for shot in data.game_positions(game).dropna(subset="rally").to_dict("records"):
        played.setdefault(shot["rally"], []).append(shot)
    chosen = []
    for shots in played.values():
        shots.sort(key=lambda shot: shot["ordem"])
        last = shots[-1]
        complete = all(shot["jogador"] in order and shot["x"] == shot["x"] and shot["y"] == shot["y"]
                       for shot in shots)  # a missing position is NaN, and NaN is not equal to itself
        serve_first = not any(shot["pancada"] == "serve" for shot in shots[1:])
        if len(shots) >= 3 and complete and serve_first and (last["winner"] or last["erro"]):
            chosen.append({"winner": bool(last["winner"]), "shots": [
                [order.index(shot["jogador"]), shot["pancada"], round(shot["x"], 2), round(shot["y"], 2)]
                for shot in shots]})
    longest = sorted(chosen, key=lambda rally: len(rally["shots"]), reverse=True)[:count]
    return [rally for rally in chosen if rally in longest][:count]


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
