"""
Columns computed from the tables of data.py: what the tools need and the data does not
say directly. The data is never changed; these columns exist only in memory.

jogos              + pontos_1, pontos_2: points won by each team; vencedor: 1, 2, or 0 for a tie
jogadores          + data; equipa: 1 or 2; metros_por_minuto: distance per minute of rally;
                     pct_pontos: share of the points the player's team won; ganhou: the team won
pancadas_por_tipo  + data
"""
from functools import cache

import numpy as np

from padelbuddy import data

TEAM = {"player1": 1, "player2": 1, "player3": 2, "player4": 2}  # the seat in a game -> its team


@cache  # computed once per run, after data.load()
def tables():
    jogos, jogadores = data.table("jogos").copy(), data.table("jogadores").copy()
    shots = data.table("pancadas_por_tipo").copy()

    points = data.table("pontos").pivot_table(index="relatorio", columns="equipa_ganha",
                                              values="pontos", aggfunc="sum", fill_value=0)
    jogos["pontos_1"] = jogos["relatorio"].map(points.get(1)).fillna(0).astype(int)
    jogos["pontos_2"] = jogos["relatorio"].map(points.get(2)).fillna(0).astype(int)
    one, two = jogos["pontos_1"], jogos["pontos_2"]
    jogos["vencedor"] = np.select([one > two, two > one], [1, 2], default=0)

    jogadores["equipa"] = jogadores["lugar"].map(TEAM)
    jogadores["metros_por_minuto"] = jogadores["distancia"] / jogadores["min_rally"]
    game = jogos[["relatorio", "data", "pontos_1", "pontos_2", "vencedor"]]
    jogadores = jogadores.merge(game, on="relatorio")
    mine = np.where(jogadores["equipa"] == 1, jogadores["pontos_1"], jogadores["pontos_2"])
    jogadores["pct_pontos"] = mine / (jogadores["pontos_1"] + jogadores["pontos_2"]) * 100
    jogadores["ganhou"] = jogadores["vencedor"] == jogadores["equipa"]

    shots = shots.merge(jogos[["relatorio", "data"]], on="relatorio")

    return {"jogos": jogos, "jogadores": jogadores, "pancadas_por_tipo": shots}


def table(name):
    """One table with its computed columns. An unknown name raises, naming the allowed ones."""
    if name not in tables():
        raise ValueError(f"Unknown table {name!r}. Allowed: {', '.join(tables())}.")
    return tables()[name]


def match_list(player=None):
    """One row per game, newest first, with the names of both teams. With a player: only their games."""
    seats = table("jogadores").dropna(subset="jogador").sort_values("lugar")
    games = table("jogos").sort_values("data", ascending=False)
    for team in (1, 2):
        names = seats[seats["equipa"] == team].groupby("relatorio")["jogador"].agg(" & ".join)
        games[f"equipa_{team}"] = games["relatorio"].map(names).fillna(f"Team {team}")
    if player:
        games = games[games["relatorio"].isin(seats.loc[seats["jogador"] == player, "relatorio"])]
    return games


def match_shots(game):
    """One game's shots: one row per player and shot type, with the player's team."""
    seats, shots = table("jogadores").dropna(subset="jogador"), table("pancadas_por_tipo")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa"]]
    return shots[shots["relatorio"] == game].merge(seats, on="jogador")


def match_players(game):
    """One game's players in court order: team, metres covered, shots, errors and winners."""
    seats = table("jogadores").dropna(subset="jogador").sort_values("lugar")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa", "distancia"]]
    totals = match_shots(game).groupby("jogador")[["pancadas", "erros", "winners"]].sum()
    return seats.merge(totals, on="jogador", how="left")  # a player without shots stays, with no numbers


def match_teams(game):
    """One game's shots, errors and winners of each team: rows 1 and 2, zero where there are none."""
    totals = match_shots(game).groupby("equipa")[["pancadas", "erros", "winners"]].sum()
    return totals.reindex([1, 2], fill_value=0).astype(int)


def match_shot_types(game, column):
    """One column (pancadas, erros or winners) per shot type, team 1 next to team 2, most played first."""
    shots = match_shots(game)
    order = shots.groupby("pancada")["pancadas"].sum().sort_values(ascending=False).index
    counts = shots.pivot_table(index="pancada", columns="equipa", values=column, aggfunc="sum", fill_value=0)
    return counts.reindex(index=order, columns=[1, 2], fill_value=0).astype(int)


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.features
    for name, frame in tables().items():
        print(f"{name}: {len(frame)} rows")
        print(frame.head(2).to_string(), "\n")
