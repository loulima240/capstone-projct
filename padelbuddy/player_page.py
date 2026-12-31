"""
Puts everything that the Players page shows about one player in one dictionary. The statistics come from
the coach's tools and the choices from player_summary.py. The page (web/players.js) only draws it.
"""
import json
import sys
from functools import cache

import numpy as np

from padelbuddy import data, features, leaders, player_summary, styles, tools

SQUARES = 20  # half of the court is 10 x 10 metres, and we split it into squares of half a metre
ZONES = [f"{depth}_{side}" for depth in ("net", "transition", "back") for side in ("left", "middle", "right")]


def read(name, **arguments):
    """Returns the result of one tool. These tools only read, so there is nothing to confirm."""
    result = tools.run_tool(name, arguments, confirm=lambda question: False)
    if "error" in result:
        raise ValueError(result["error"])
    return result


def squares(shots):
    """Counts the shots hit in each square of the court, row by row from the net."""
    edges = np.linspace(0, 10, SQUARES + 1)
    x, y = (shots["x"] + 5).clip(0, 10), shots["y"].clip(0, 10)  # a ball hit outside counts at the edge
    return np.histogram2d(y, x, bins=[edges, edges])[0].astype(int).ravel().tolist()


def court(player):
    """Returns the squares and the nine zones, for all the shots, the winners, the errors and each shot
    type."""
    shots = data.positions(player).dropna(subset=["x", "y"])
    groups = {"all": shots, "winners": shots[shots["winner"].eq(True)],
              "errors": shots[shots["erro"].eq(True)], **dict(list(shots.groupby("pancada")))}
    return {name: {"squares": squares(rows), "zones": [int((rows["zona"] == zone).sum()) for zone in ZONES]}
            for name, rows in groups.items()}


def last_dots(player, count=5):
    """Returns where the winners and errors of the last games were hit, with one dot each, [x, y] in
    metres."""
    shots = data.positions(player).dropna(subset=["x", "y"])
    seats = features.table("jogadores")
    newest = seats[seats["jogador"] == player].sort_values("data", ascending=False).head(count)
    shots = shots[shots["relatorio"].isin(newest["relatorio"])]
    return {name: shots.loc[shots[column].eq(True), ["x", "y"]].round(2).to_numpy().tolist()
            for name, column in {"winners": "winner", "errors": "erro"}.items()}


def season_change(player):
    """Compares the first half of the player's months with the second. Returns the points won, and the
    shots where the share of errors went down and up the most. None with fewer than two months."""
    months = player_summary.by_month(player)["points_won_pct"]
    if len(months) < 2:
        return None
    middle = len(months) // 2
    shots = features.table("pancadas_por_tipo")
    shots = shots[shots["jogador"] == player]
    late = (shots["data"].dt.strftime("%Y-%m") >= months.index[middle]).rename("late")
    totals = shots.groupby(["pancada", late])[["pancadas", "erros"]].sum().unstack(fill_value=0)
    rows = []
    for shot_type, row in totals.iterrows():
        played = [row.get(("pancadas", half), 0) for half in (False, True)]
        if min(played) >= player_summary.MIN_SHOTS:
            before, after = row["erros", False] / played[0] * 100, row["erros", True] / played[1] * 100
            rows.append({"shot_type": shot_type, "before": round(before, 1), "after": round(after, 1)})
    rows.sort(key=lambda r: r["after"] - r["before"])
    return {"points_before": round(months.iloc[:middle].mean(), 1),
            "points_after": round(months.iloc[middle:].mean(), 1),
            "better": rows[0] if rows and rows[0]["after"] < rows[0]["before"] else None,
            "worse": rows[-1] if rows and rows[-1]["after"] > rows[-1]["before"] else None}


def last_games(player, count=5):
    """Returns the player's last games, with the score from their side, their partner and the
    opponents."""
    seats = features.table("jogadores").dropna(subset="jogador")
    games = features.table("jogos").set_index("relatorio")
    rows = []
    newest = seats[seats["jogador"] == player].sort_values("data", ascending=False).head(count)
    for _, mine in newest.iterrows():
        game, others = games.loc[mine["relatorio"]], seats[seats["relatorio"] == mine["relatorio"]]
        order = 1 if mine["equipa"] == 1 else -1  # the data always has team 1 first
        if "resultado" in game:
            score = " ".join("-".join(one_set.split("-")[::order]) for one_set in game["resultado"].split())
        else:
            mine_first = [game["pontos_1"], game["pontos_2"]][::order]
            score = f"{mine_first[0]}-{mine_first[1]} points"
        same_team = others["equipa"] == mine["equipa"]
        rows.append({"match": mine["relatorio"], "date": f"{mine['data']:%Y-%m-%d}",
                     "won": bool(mine["ganhou"]), "score": score,
                     "partners": others.loc[same_team & (others["jogador"] != player), "jogador"].tolist(),
                     "opponents": others.loc[~same_team, "jogador"].tolist()})
    return rows


def last_together(player, count=5):
    """Returns the last games with each partner, True for the ones they won. The newest is at the end."""
    seats = features.table("jogadores").sort_values("data")
    mine = seats.loc[seats["jogador"] == player, ["relatorio", "equipa"]]
    partners = seats.merge(mine, on=["relatorio", "equipa"])
    partners = partners[partners["jogador"] != player]
    return {partner: rows["ganhou"].tail(count).astype(bool).tolist()
            for partner, rows in partners.groupby("jogador")}


@cache  # only calculated once per player, because the games don't change while the app runs
def page_data(player):
    partners = read("player_partners", player=player)
    shots = read("player_shots", player=player)["shots"]
    strong, weak = player_summary.strong_and_weak(shots)
    speeds = features.table("pancadas_por_tipo").query("jogador == @player")
    measured = speeds["com_velocidade"].sum()
    return {
        "name": player,
        "side": player_summary.usual_side(player),
        "overall": partners["overall"],
        "ball_kmh": round(speeds["velocidade_total"].sum() / measured) if measured else None,
        "metres_per_minute": read("player_movement", player=player)["metres_per_minute_of_rally"],
        "rank": leaders.rank(player),
        "court": court(player),
        "dots": last_dots(player),
        "shots": shots,
        "strong": strong[0]["shot_type"] if strong else None,
        "weak": weak[0]["shot_type"] if weak else None,
        "style": styles.player_style(player),
        "months": [{"month": month, "points_won_pct": round(row["points_won_pct"], 1)}
                   for month, row in player_summary.by_month(player).iterrows()],
        "change": season_change(player),
        "last_games": last_games(player),
        "best_partner": player_summary.best_partner(partners["partners"]),
        "min_games": player_summary.MIN_GAMES,
        "partners": partners["partners"],
        "together": last_together(player),
    }


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.player_page P67
    print(json.dumps(page_data(sys.argv[1]), indent=1)[:3000])
