"""Tests the data that the Profile page receives, for a player with games and for a new one with only
photo results."""
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import accounts, config, leaders, names, player_summary, profile_page, store, tools
from web import draw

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


@pytest.mark.parametrize("name, wants", [
    ("Lourenço Lima", []),  # already a recorded player, so there is nothing to choose
    ("Rita Nova", ["P02"]),  # P01 belongs to the other account
    (None, ["P01", "P02"])])
def test_only_who_has_no_recorded_player_yet_can_choose(name, wants, monkeypatch):
    accounts.sign_up({"email": "first@mail.pt", "name": "Lourenço Lima", "password": "long password",
                      "agree": "yes"})
    if name == "Rita Nova":
        accounts.sign_up({"email": "rita@mail.pt", "name": name, "password": "long password",
                      "agree": "yes"})
    email = {"Lourenço Lima": "first@mail.pt", "Rita Nova": "rita@mail.pt"}.get(name)
    account = email and store.make_accounts().by_email(email)
    listed = {"players": [{"player": "P01"}, {"player": "P02"}], "new_players": []}
    monkeypatch.setattr(tools, "run_tool", lambda *args, **more: listed)
    drawn = {}
    monkeypatch.setattr(draw, "draw", lambda page, data, key: drawn.update(data) or SimpleNamespace(act=None))
    app = AppTest.from_file(str(config.ROOT / "pages" / "profile.py"))
    app.session_state["account"], app.session_state["me"] = account, account and account["player"]
    app.run()
    assert not app.exception
    assert [player for player in drawn["names"] if player in names.NAMES] == wants
