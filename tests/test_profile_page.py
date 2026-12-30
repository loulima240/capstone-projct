"""Tests the data that the Profile page receives, for a player with games and for a new one with only
photo results."""
import pytest

from padelbuddy import config, leaders, player_summary, profile_page, store

OVERALL = {"games": 10, "won_games": 6, "won_points_pct": 52.0}
TOOLS = {
    "player_partners": {"overall": OVERALL,
                        "partners": [{"partner": f"P{n}", "games": 9 - n, "won_games": 2,
                                      "won_points_pct": 50.0} for n in range(5)]},
    "player_movement": {"metres_per_minute_of_rally": 33.0, "time_share_pct": {"net": 40.0}},
    "player_shots": {"shots": [{"shot_type": "smash", "shots": 50, "error_vs_average": 0.5},
                               {"shot_type": "backhand", "shots": 50, "error_vs_average": 1.5}]},
}


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(profile_page, "read", lambda name, player: TOOLS[name])
    monkeypatch.setattr(player_summary, "usual_side", lambda player: "left")
    monkeypatch.setattr(leaders, "rank", lambda player: {"place": 2, "of": 8})
    store.make_goals().add_goal({"player": "P07", "goal": "Lob deeper"})
    store.make_goals().add_goal({"player": "P01", "goal": "Someone else's"})
    store.make_results().add_result({"player": "Ana", "won": True})


def test_a_player_with_games_has_the_card_and_only_their_goals():
    page = profile_page.page_data("P07")
    assert [goal["goal"] for goal in page["goals"]] == ["Lob deeper"]
    assert (page["stats"]["strong"], page["stats"]["weak"]) == ("smash", "backhand")
    assert page["stats"]["rank"] == {"place": 2, "of": 8}
    assert [row["partner"] for row in page["stats"]["partners"]] == ["P0", "P1", "P2"]


def test_a_new_player_has_only_their_results():
    assert profile_page.page_data("Ana", recorded=False) == {
        "name": "Ana", "goals": [], "won": 1, "lost": 0, "stats": None}
