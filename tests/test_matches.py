"""Tests the Matches page with three small games, without real data, a key or network."""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features, match_page, match_summary
from web import draw

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "matches.py")
SEATS = ["player1", "player2", "player3", "player4"]

def shot(player, kind, erro=False, winner=False, x=None, y=None):
    return {"relatorio": "G1", "jogador": player, "pancada": kind, "erro": erro, "winner": winner,
            "velocidade_bola_kmh": 50.0, "adversario_atras": True, "x": x, "y": y}

@pytest.fixture(autouse=True)
def three_games(tmp_path, monkeypatch):
    # G1 is the newest. P1 and P2 beat P3 and P4 by 2 points to 1, and P4 hits no shot. In G2, P3 and P5
    # beat P1 and P2 by 1 to 0. G3 is the oldest, a tie between P1 and P2 and P3 and P4. Only G1 has
    # shots.
    four = ["P1", "P2", "P3", "P4"]
    line_ups = {"G1": four, "G2": ["P1", "P2", "P3", "P5"], "G3": four}
    tables = {
        "jogos": pd.DataFrame({"relatorio": ["G3", "G1", "G2"], "clube": ["C1", "C1", "C2"], "campo": "K1",
                               "data": pd.to_datetime(
                                   ["2026-03-01 10:00", "2026-09-01 18:30", "2026-05-01 09:00"]),
                               "minutos": 75.4, "rallies": [2, 3, 1]}),
        "jogadores": pd.DataFrame([
            {"relatorio": game, "lugar": seat, "jogador": player, "lado": "left", "distancia": 1000.0,
             "min_rally": 25.0}
            for game, players in line_ups.items() for seat, player in zip(SEATS, players, strict=True)]),
        "rallies": pd.DataFrame({"relatorio": ["G1", "G1", "G1", "G2", "G3", "G3"],
                                 "equipa_ganha": [1, 1, 2, 2, 1, 2]}),
        "pancadas": pd.DataFrame([
            shot("P1", "smash", winner=True, x=-2.0, y=0.5), shot("P1", "smash", winner=True),
            shot("P2", "backhand"),
            shot("P2", "backhand"), shot("P2", "backhand", erro=True),
            shot("P3", "backhand", erro=True, x=1.5, y=9.0), shot("P3", "backhand", erro=True),
            shot("P3", "backhand", erro=True), shot("P3", "forehand_lob")]),
    }
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in tables.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    data.game_positions.cache_clear()
    features.tables.cache_clear()
    match_page.match_rows.cache_clear()
    match_page.page_data.cache_clear()
    yield
    data.load.cache_clear()
    data.game_positions.cache_clear()
    features.tables.cache_clear()
    match_page.match_rows.cache_clear()
    match_page.page_data.cache_clear()

def open_page():
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not app.exception
    return app

# Tests for the numbers, in match_summary.py.

def test_the_games_come_newest_first():
    assert list(match_summary.match_list()["relatorio"]) == ["G1", "G2", "G3"]

@pytest.mark.parametrize("column, backhand, smash", [("pancadas", [3, 3], [2, 0]), ("erros", [1, 3], [0, 0]),
                                                     ("winners", [0, 0], [2, 0])])
def test_the_shot_types_of_each_team_most_played_first(column, backhand, smash):
    types = match_summary.match_shot_types("G1", column)
    assert list(types.index) == ["backhand", "smash", "forehand_lob"]
    assert list(types.loc["backhand"]) == backhand
    assert list(types.loc["smash"]) == smash

# Tests for everything the page shows, in match_page.py.

def test_the_list_has_everyones_matches_or_one_players():
    assert [row["id"] for row in match_page.match_rows()] == ["G1", "G2", "G3"]
    assert match_page.match_rows("P5") == [{"id": "G2", "date": "2026-05-01", "sets": [], "points": [0, 1],
                                            "winner": 2, "teams": ["P1 & P2", "P3 & P5"]}]

def test_one_match_has_its_result_and_its_four_players():
    match = match_page.page_data("G1")
    assert (match["teams"], match["points"], match["winner"]) == (["P1 & P2", "P3 & P4"], [2, 1], 1)
    assert (match["place"], match["minutes"], match["rallies"]) == ("C1, K1", 75, 3)
    assert match["types"][0] == {"shot_type": "backhand", "shots": [3, 3], "errors": [1, 3],
                                 "winners": [0, 0]}
    assert [player["errors"] for player in match["players"]] == [0, 1, 3, 0]  # P4 hit no shot

def test_the_dots_keep_the_team_and_leave_out_shots_without_a_position():
    assert match_page.page_data("G1")["dots"] == {"errors": [[2, 1.5, 9.0]], "winners": [[1, -2.0, 0.5]]}

def test_the_score_has_team_1_first():
    assert match_page.score({"resultado": "6-7 5-7"}) == [[6, 7], [5, 7]]

def test_a_tie_has_no_winner_and_a_match_can_have_no_shots():
    match = match_page.page_data("G3")
    assert match["winner"] == 0
    assert match["types"] == [] and match["dots"] == {"errors": [], "winners": []}

# Tests for the page.

def test_the_page_opens_on_the_newest_match_or_on_the_one_chosen():
    app = open_page()
    assert app.session_state.matches_match == "G1"
    app.session_state.matches_match = "G3"
    app.run()
    assert not app.exception
    assert app.session_state.matches_match == "G3"

def test_with_one_player_the_page_opens_on_their_newest_match():
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state.matches_player, app.session_state.matches_match = "P5", "G1"  # P5 did not play G1
    app.run()
    assert not app.exception
    assert app.session_state.matches_match == "G2"

@pytest.mark.parametrize("only, opens", [("", "G1"), ("P5", "G2")])
def test_a_new_player_sees_the_other_matches_only_after_asking(monkeypatch, only, opens):
    sent, answers = [], [None, only]
    monkeypatch.setattr(draw, "draw", lambda name, data, key: (
        sent.append(data["match"]) or SimpleNamespace(only=answers.pop(0) if answers else None, act=None)))
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state.me = "Ana"
    app.run()
    assert sent == [None]
    app.run()  # the answer comes, and the page runs again with the match
    assert not app.exception
    assert sent[-1]["id"] == opens

def test_without_data_the_page_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    app = open_page()
    assert app.title[0].value == "Matches"
    assert "could not be read" in app.error[0].value

def test_the_page_replays_only_complete_rallies(monkeypatch):
    def hit(rally, order, player, kind="backhand", x=1.0, erro=False, winner=False):
        return {**shot(player, kind, erro, winner, x, 5.0), "rally": f"rally{rally}", "ordem": order,
                "zona": "net_left" if x is None else "back_left"}

    rows = [hit(0, 2, "P3"), hit(0, 1, "P1", "serve"), hit(0, 3, "P2", "smash", winner=True),
            hit(1, 1, "P1"), hit(1, 2, "P3"), hit(1, 3, "P2"),  # nobody hit a winner or an error
            hit(2, 1, "P1"), hit(2, 2, "P3", x=None), hit(2, 3, "P2", erro=True)]  # no place
    monkeypatch.setattr(data, "shots_where", lambda column, value: pd.DataFrame(rows))
    assert match_page.rallies("G1") == [{"number": 1, "winner": True, "score": {
        "set": 1, "games": "0-0", "points": "0-0", "side": "right"}, "shots": [
        [0, "serve", 1.0, 5.0], [2, "backhand", 1.0, 5.0], [1, "smash", 1.0, 5.0]]}]

def test_a_shot_without_a_place_goes_to_the_middle_of_its_zone(monkeypatch):
    rows = [{**shot("P1", "serve", winner=True, x=x, y=y), "rally": f"rally{n}", "ordem": 1,
             "zona": "back_left"}
            for n, (x, y) in enumerate([(-3.0, 8.0), (-2.0, 9.0), (None, None)])]
    monkeypatch.setattr(data, "shots_where", lambda column, value: pd.DataFrame(rows))
    assert match_page.rallies("G1")[2]["shots"] == [[0, "serve", -2.5, 8.5]]

def test_the_score_before_each_point_follows_the_rules_of_padel():
    def shown(winners):
        return [" ".join(str(part) for part in at.values()) for at in match_page.score_before(winners)]

    assert shown([2, 2, 2, 2, 1]) == ["1 0-0 0-0 right", "1 0-0 0-15 left", "1 0-0 0-30 right",
                                      "1 0-0 0-40 left", "1 0-1 0-0 right"]
    assert shown([1, 1, 1, 2, 2, 2, 1, 2, 2, 2, 1])[6:] == [
        "1 0-0 40-40 right", "1 0-0 Ad-40 left", "1 0-0 40-40 right", "1 0-0 40-Ad left", "1 0-1 0-0 right"]
    six_all = ([1] * 4 + [2] * 4) * 6
    assert shown(six_all + [1] * 7 + [2])[-2:] == ["1 6-6 6-0 right", "2 0-0 0-0 right"]

def test_without_the_winner_of_a_point_the_next_scores_are_not_known():
    assert match_page.score_before([1, None, 2])[2] is None

def test_the_rallies_are_counted_in_the_order_they_were_played(monkeypatch):
    # the data can bring rally10 before rally2, that is won by team 2
    rows = [{**shot(player, "serve", winner=True, x=1.0, y=8.0), "rally": rally, "ordem": 1,
             "zona": "back_left"}
            for rally, player in [("rally10", "P1"), ("rally2", "P3")]]
    monkeypatch.setattr(data, "shots_where", lambda column, value: pd.DataFrame(rows))
    assert [rally["score"]["points"] for rally in match_page.rallies("G1")] == ["0-0", "0-15"]

def test_a_match_without_the_order_of_the_shots_has_no_rallies():
    assert match_page.rallies("G1") == []

def test_the_club_and_the_court_are_in_english():
    assert match_page.place({"clube": "Clube 3", "campo": "Campo 2"}) == "Club 3, Court 2"
    assert match_page.place({}) == ""
