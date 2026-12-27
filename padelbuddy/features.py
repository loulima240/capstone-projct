"""
Columns computed from the tables of data.py: what the tools need and the data does not
say directly. The data is never changed; these columns exist only in memory.

jogos              + pontos_1, pontos_2: points won by each team; vencedor: 1 or 2, the team that
                     won more sets (by points, 0 for a tie, when the data has no sets)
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
    if "sets_1" in jogos:  # the score in sets decides, as in padel: fewer points can still win
        jogos["vencedor"] = np.where(jogos["sets_1"] > jogos["sets_2"], 1, 2)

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


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.features
    for name, frame in tables().items():
        print(f"{name}: {len(frame)} rows")
        print(frame.head(2).to_string(), "\n")
