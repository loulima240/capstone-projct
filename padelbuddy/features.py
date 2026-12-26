"""
Columns computed from the four tables of data.py: what the tools need and the data does not
say directly. The tables in data/ are never changed; these columns exist only in memory.

jogos       + pontos_1, pontos_2: points won by each team; vencedor: 1, 2, or 0 for a tie
jogadores   + data; equipa: 1 or 2; metros_por_minuto: distance per minute of rally;
              pct_pontos: share of the points the player's team won; ganhou: the team won the game
pancadas    + data; equipa: 1 or 2; ultima: the last shot of its rally
"""
from functools import cache

import numpy as np

from padelbuddy import data

TEAM = {"player1": 1, "player2": 1, "player3": 2, "player4": 2}  # the seat in a game -> its team


@cache  # computed once per run, after data.load()
def tables():
    jogos, jogadores, pancadas = (data.table(name).copy() for name in ["jogos", "jogadores", "pancadas"])

    points = data.table("rallies").groupby(["relatorio", "equipa_ganha"]).size().unstack(fill_value=0)
    jogos["pontos_1"] = jogos["relatorio"].map(points[1]).fillna(0).astype(int)
    jogos["pontos_2"] = jogos["relatorio"].map(points[2]).fillna(0).astype(int)
    one, two = jogos["pontos_1"], jogos["pontos_2"]
    jogos["vencedor"] = np.select([one > two, two > one], [1, 2], default=0)

    jogadores["equipa"] = jogadores["lugar"].map(TEAM)
    jogadores["metros_por_minuto"] = jogadores["distancia"] / jogadores["min_rally"]
    game = jogos[["relatorio", "data", "pontos_1", "pontos_2", "vencedor"]]
    jogadores = jogadores.merge(game, on="relatorio")
    mine = np.where(jogadores["equipa"] == 1, jogadores["pontos_1"], jogadores["pontos_2"])
    jogadores["pct_pontos"] = mine / (jogadores["pontos_1"] + jogadores["pontos_2"]) * 100
    jogadores["ganhou"] = jogadores["vencedor"] == jogadores["equipa"]

    pancadas["equipa"] = pancadas["lugar"].map(TEAM)
    last = pancadas.groupby(["relatorio", "bloco", "rally"])["ordem"].transform("max")
    pancadas["ultima"] = pancadas["ordem"] == last
    pancadas = pancadas.merge(jogos[["relatorio", "data"]], on="relatorio")

    return {"jogos": jogos, "jogadores": jogadores, "pancadas": pancadas}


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
