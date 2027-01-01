"""Puts everything that the Profile page shows about the user's player in one dictionary (web/profile.js
draws it)."""
import json
import sys

from padelbuddy import leaders, player_summary, store
from padelbuddy.player_page import read


def page_data(player, goals, recorded=True):
    """goals is where the goals that this person can see are. With recorded=False it is a new player, saved by
    name, who can only have results from photos."""
    results = [row for row in store.make_results().all_results() if row["player"] == player]
    kept = {"name": player, "goals": [g for g in goals.all_goals() if g["player"] == player],
            "won": sum(row["won"] for row in results), "lost": sum(not row["won"] for row in results)}
    if not recorded:
        return {**kept, "stats": None}
    partners, movement = read("player_partners", player=player), read("player_movement", player=player)
    strong, weak = player_summary.strong_and_weak(read("player_shots", player=player)["shots"])
    return {**kept, "stats": {
        "side": player_summary.usual_side(player),
        "rank": leaders.rank(player),
        "min_games": leaders.MIN_GAMES,  # to have a place in the table
        "overall": partners["overall"],
        "metres_per_minute": movement["metres_per_minute_of_rally"],
        "net_pct": movement["time_share_pct"]["net"],
        "strong": strong[0]["shot_type"] if strong else None,
        "weak": weak[0]["shot_type"] if weak else None,
        "partners": partners["partners"][:3],
    }}


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.profile_page P67
    print(json.dumps(page_data(sys.argv[1], store.make_goals()), indent=1))
