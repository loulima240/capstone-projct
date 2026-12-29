"""Tests what there is to do on Home, for a player with recorded matches and for a new one."""
import datetime

import pytest

from padelbuddy import club_page, config, home_page, store

TODAY = datetime.date.today()
MATCH = {"id": "G9", "date": "2026-12-01", "sets": [[6, 4], [6, 3]], "points": [60, 50], "winner": 1,
         "teams": ["Rui Prata & Abel Pinto", "Marco Pires & Hugo Cruz"]}


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    shots = [{"shot_type": "smash", "shots": 90, "error_vs_average": 0.5, "error_pct": 5.0,
              "all_players_error_pct": 10.0},
             {"shot_type": "backhand", "shots": 90, "error_vs_average": 1.5, "error_pct": 15.0,
              "all_players_error_pct": 10.0}]
    monkeypatch.setattr(home_page, "read", lambda name, player: {"shots": shots})
    monkeypatch.setattr(home_page.match_page, "match_rows", lambda player: [MATCH])


def open_game(host, days):
    club_page.act(host, {"do": "open", "day": str(TODAY + datetime.timedelta(days=days)), "time": "19:30",
                         "place": f"Club of {host}", "note": "", "mood": "friendly", "seat": 0})


def test_a_new_player_has_nothing_yet():
    assert home_page.to_do("Ana Silva") == {"game": None, "practice": {"goal": None, "shot": None},
                                            "last": None, "results": 0}


def test_their_own_game_comes_before_an_earlier_one_with_a_free_seat():
    open_game("P05", 1)
    game = home_page.next_game("Ana Silva")
    assert (game["mine"], game["place"], game["seats_left"]) == (False, "Club of P05", 3)
    open_game("Ana Silva", 4)
    assert home_page.next_game("Ana Silva")["mine"]


def test_a_player_with_matches_sees_the_weakest_shot_and_the_last_match_from_their_side():
    store.make_goals().add_goal({"player": "P07", "goal": "Old"})
    store.make_goals().add_goal({"player": "P07", "goal": "New"})
    to_do = home_page.to_do("P07")  # Marco Pires, in team 2
    assert to_do["practice"]["goal"] == "New" and to_do["practice"]["shot"]["name"] == "backhand"
    assert (to_do["last"]["team"], to_do["last"]["won"]) == (2, False)
    assert to_do["last"]["against"] == "Rui Prata & Abel Pinto"
