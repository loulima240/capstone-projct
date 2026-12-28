"""
What the Players page shows about one player, worked out here so the page only displays it
(Week 9: no rule of the application lives in the interface). It reads the tables of features.py
and the results of the coach's tools, and changes neither.
"""
from padelbuddy import features

MIN_SHOTS = 20  # a shot played fewer times says too little to judge
MIN_GAMES = 5  # and so do fewer games with a partner, or against an opponent
MIN_PLAN_SHOTS = 300  # for a plan against an opponent: leaves out rare shots, such as the serve


def usual_side(player):
    """The side the player was on in most games."""
    seats = features.table("jogadores")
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
    seats, shots = features.table("jogadores"), features.table("pancadas_por_tipo")
    seats, shots = seats[seats["jogador"] == player], shots[shots["jogador"] == player]
    months = seats.groupby(seats["data"].dt.strftime("%Y-%m"))["pct_pontos"].mean().to_frame("points_won_pct")
    totals = shots.groupby(shots["data"].dt.strftime("%Y-%m"))[["pancadas", "erros"]].sum()
    months["error_pct"] = totals["erros"] / totals["pancadas"] * 100  # empty in a month without shots
    return months
