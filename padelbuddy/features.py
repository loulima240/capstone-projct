"""
Columns computed from the tables of data.py: what the tools need and the data does not
say directly. The data is never changed; these columns exist only in memory.

jogos              + pontos_1, pontos_2: points won by each team; vencedor: 1, 2, or 0 for a tie
jogadores          + data; equipa: 1 or 2; metros_por_minuto: distance per minute of rally;
                     pct_pontos: share of the points the player's team won; ganhou: the team won
pancadas_por_tipo  + data

Below the tables, what the Players page shows about one player: the page only displays it.
"""
from functools import cache

import numpy as np

from padelbuddy import data

TEAM = {"player1": 1, "player2": 1, "player3": 2, "player4": 2}  # the seat in a game -> its team
MIN_SHOTS = 20  # a shot played fewer times says too little to judge
MIN_GAMES = 3  # and so do fewer games with a partner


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


def usual_side(player):
    """The side the player was on in most games."""
    seats = tables()["jogadores"]
    return seats[seats["jogador"] == player]["lado"].mode()[0]


def strong_and_weak(shots):
    """The player's two strongest shots and the two to practise, from the shots of player_shots.
    error_vs_average decides: below 1, fewer errors than the average player."""
    judged = [s for s in shots if s["shots"] >= MIN_SHOTS and s["error_vs_average"] is not None]
    judged.sort(key=lambda s: s["error_vs_average"])
    strong = [s for s in judged if s["error_vs_average"] < 1][:2]
    weak = [s for s in reversed(judged) if s["error_vs_average"] > 1][:2]  # the worst first
    if not weak and len(judged) > 2:  # as the coach: the weakest of their own shots, average or not
        weak = judged[-1:]
    return strong, weak


def best_partner(partners):
    """The partner with the highest share of points won, from the partners of player_partners."""
    regular = [p for p in partners if p["games"] >= MIN_GAMES]
    return max(regular, key=lambda p: p["won_points_pct"], default=None)


def by_month(player):
    """One row per month with games: the share of points won and the share of shots that were errors."""
    seats, shots = tables()["jogadores"], tables()["pancadas_por_tipo"]
    seats, shots = seats[seats["jogador"] == player], shots[shots["jogador"] == player]
    months = seats.groupby(seats["data"].dt.strftime("%Y-%m"))["pct_pontos"].mean().to_frame("points_won_pct")
    totals = shots.groupby(shots["data"].dt.strftime("%Y-%m"))[["pancadas", "erros"]].sum()
    months["error_pct"] = totals["erros"] / totals["pancadas"] * 100  # empty in a month without shots
    return months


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
