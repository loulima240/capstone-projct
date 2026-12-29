"""
Calculates what the Players page shows about one player, so that the page only has to display it (in
Week 9 we saw that the interface should not have rules of the application). It uses the tables of
features.py and the results of the coach's tools, and doesn't change them.
"""
from padelbuddy import features

MIN_SHOTS = 20  # with fewer shots of one type we can't say much about it
MIN_GAMES = 5  # the same for games with a partner or against an opponent
MIN_PLAN_SHOTS = 300  # for a plan against an opponent, to leave out rare shots such as the serve


def usual_side(player):
    """Returns the side where the player played most games."""
    seats = features.table("jogadores")
    return seats[seats["jogador"] == player]["lado"].mode()[0]


def strong_and_weak(shots):
    """Returns the player's two strongest shots and the two to practise, from the shots of player_shots.
    We use error_vs_average, and below 1 means fewer errors than the average player."""
    judged = [s for s in shots if s["shots"] >= MIN_SHOTS and s["error_vs_average"] is not None]
    judged.sort(key=lambda s: s["error_vs_average"])
    strong = [s for s in judged if s["error_vs_average"] < 1][:2]
    weak = [s for s in reversed(judged) if s["error_vs_average"] > 1][:2]  # the worst first
    # Like the coach, we pick the weakest of their own shots, even if it is better than average.
    if not weak and len(judged) > 2:
        weak = judged[-1:]
    return strong, weak


def best_partner(partners):
    """Returns the partner with the highest share of points won, from the partners of player_partners."""
    regular = [p for p in partners if p["games"] >= MIN_GAMES]
    return max(regular, key=lambda p: p["won_points_pct"], default=None)


def by_month(player):
    """Returns one row per month with games, with the share of points won and the share of shots that were
    errors."""
    seats, shots = features.table("jogadores"), features.table("pancadas_por_tipo")
    seats, shots = seats[seats["jogador"] == player], shots[shots["jogador"] == player]
    months = seats.groupby(seats["data"].dt.strftime("%Y-%m"))["pct_pontos"].mean().to_frame("points_won_pct")
    totals = shots.groupby(shots["data"].dt.strftime("%Y-%m"))[["pancadas", "erros"]].sum()
    months["error_pct"] = totals["erros"] / totals["pancadas"] * 100  # empty in a month without shots
    return months
