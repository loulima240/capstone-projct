"""The table of leaders, with the players in order for some numbers of the season."""
from padelbuddy import features

MIN_GAMES = 20  # with fewer games, one good week could put a player first
# key -> (title, unit, decimals)
METRICS = {
    "matches": ("Matches won", "%", 0),
    "winners": ("Winners per error", "", 2),
    "distance": ("Metres run per minute of play", " m", 1),
}


def table():
    """Returns one row per player with enough games, with the games played and the numbers in METRICS.
    points is the share of points won, which only rank() uses."""
    seats, shots = features.table("jogadores"), features.table("pancadas_por_tipo")
    players = seats.groupby("jogador").agg(
        games=("relatorio", "nunique"), points=("pct_pontos", "mean"), matches=("ganhou", "mean"),
        distance=("metros_por_minuto", "mean"))
    players["matches"] *= 100
    totals = shots.groupby("jogador")[["winners", "erros"]].sum()
    players["winners"] = totals["winners"] / totals["erros"].where(totals["erros"] > 0)  # empty if no errors
    return players[players["games"] >= MIN_GAMES]


def leaders(metric, count=8):
    """Returns the first players of one metric, best first."""
    rows = table().dropna(subset=metric).sort_values(metric, ascending=False).head(count)
    decimals = METRICS[metric][2]
    return [{"player": player, "games": int(row["games"]), "value": f"{row[metric]:.{decimals}f}"}
            for player, row in rows.iterrows()]


def rank(player):
    """Returns the player's place by points won and how many players are in the table. None without enough
    games."""
    order = list(table().sort_values("points", ascending=False).index)
    return {"place": order.index(player) + 1, "of": len(order)} if player in order else None


def season_totals():
    games, seats = features.table("jogos"), features.table("jogadores")
    return {"players": int(seats["jogador"].nunique()), "matches": len(games),
            "points": int((games["pontos_1"] + games["pontos_2"]).sum()),
            "shots": int(features.table("pancadas_por_tipo")["pancadas"].sum())}


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.leaders
    print(season_totals())
    for name in METRICS:
        print(name, leaders(name, 3))
