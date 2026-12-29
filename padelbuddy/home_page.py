"""
What someone with an account has to do, for the Home page. It shows the next game in the Club, what to
practise and the last match. A new player sees the first steps instead (web/home.js draws them).
"""
import json
import sys

from padelbuddy import club_page, match_page, names, player_summary, store
from padelbuddy.player_page import read


def next_game(player):
    """Returns the player's next game in the Club. If there is none, returns the first game of other
    players with a free seat, or None."""
    games = club_page.open_games(store.make_club())
    mine = [game for game in games if player in game["seats"]]
    free = [game for game in games if None in game["seats"]]
    if not mine and not free:
        return None
    game = (mine or free)[0]
    return {"mine": bool(mine), "day": game["day"], "time": game["time"], "place": game["place"],
            "seats_left": game["seats"].count(None)}


def practice(player):
    """Returns the newest goal that the player saved, and the shot to practise if there are recorded
    games."""
    goals = [goal["goal"] for goal in store.make_goals().all_goals() if goal["player"] == player]
    weak = None
    if player in names.NAMES:
        _, weakest = player_summary.strong_and_weak(read("player_shots", player=player)["shots"])
        weak = weakest[0] if weakest else None
    return {"goal": goals[-1] if goals else None,
            "shot": weak and {"name": weak["shot_type"], "error_pct": weak["error_pct"],
                              "all_players_error_pct": weak["all_players_error_pct"]}}


def last_match(player):
    """Returns the newest recorded match of the player, or None."""
    rows = match_page.match_rows(player) if player in names.NAMES else []
    if not rows:
        return None
    match = rows[0]
    team = 1 if names.name(player) in match["teams"][0].split(" & ") else 2
    return {"id": match["id"], "date": match["date"], "score": match["sets"] or [match["points"]],
            "against": match["teams"][2 - team], "team": team, "won": match["winner"] == team}


def to_do(player):
    results = [row for row in store.make_results().all_results() if row["player"] == player]
    return {"game": next_game(player), "practice": practice(player), "last": last_match(player),
            "results": len(results)}


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.home_page P67
    print(json.dumps(to_do(sys.argv[1]), indent=1))
