"""Tests the data that the Players page receives, and that the page opens. It uses two small games,
without real data or network."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features, player_page
from web import draw

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "players.py")
SEATS = ["player1", "player2", "player3", "player4"]

def shot(game, player, kind="backhand", zone="back_left", x=-4.0, y=9.0, erro=False, winner=False):
    return {"relatorio": game, "jogador": player, "pancada": kind, "zona": zone, "x": x, "y": y,
            "erro": erro, "winner": winner, "velocidade_bola_kmh": 50.0, "adversario_atras": True}

def forget():
    data.load.cache_clear()
    data.positions.cache_clear()
    features.tables.cache_clear()
    player_page.page_data.cache_clear()

@pytest.fixture(autouse=True)
def two_games(tmp_path, monkeypatch):
    # In G1, P1 and P2 beat P3 and P4 by 2 sets to 0. In G2, the newest, P3 and P5 lose to P1 and P2. P4
    # and P5 hit no shot.
    line_ups = {"G1": ["P1", "P2", "P3", "P4"], "G2": ["P3", "P5", "P1", "P2"]}
    tables = {
        "jogos": pd.DataFrame({"relatorio": ["G1", "G2"],
                               "data": pd.to_datetime(["2026-03-01", "2026-09-01"]),
                               "resultado": ["6-4 6-3", "6-4 3-6 5-7"], "sets_1": [2, 1], "sets_2": [0, 2]}),
        "jogadores": pd.DataFrame([
            {"relatorio": game, "lugar": seat, "jogador": player, "lado": "left", "distancia": 1000.0,
             "min_rally": 25.0, "velocidade_media": 5.0, "velocidade_max": 15.0,
             "net": 0.4, "transition": 0.1, "back": 0.5}
            for game, players in line_ups.items() for seat, player in zip(SEATS, players, strict=True)]),
        "rallies": pd.DataFrame({"relatorio": ["G1", "G1", "G2"], "equipa_ganha": [1, 2, 2]}),
        "pancadas": pd.DataFrame([
            shot("G1", "P1", erro=True),
            shot("G1", "P1", "smash", "net_middle", x=0.1, y=0.2, winner=True),
            shot("G2", "P1", "smash", "net_right", x=6.0, y=-0.1),  # hit outside the court
            shot("G2", "P1", x=None, y=None),  # no position
            shot("G1", "P2"), shot("G2", "P3")]),
    }
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in tables.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    forget()
    yield
    forget()

def test_each_shot_is_counted_in_its_square_and_zone():
    court = player_page.court("P1")
    assert sum(court["all"]["squares"]) == 3  # the one with no position is left out
    assert court["all"]["squares"][18 * 20 + 2] == 1  # 9 m from the net, 1 m from the left wall
    assert court["all"]["squares"][19] == 1  # the ball hit outside counts at the edge
    assert court["all"]["zones"] == [0, 1, 1, 0, 0, 0, 1, 0, 0]

def test_the_court_can_show_winners_errors_or_one_type_of_shot():
    court = player_page.court("P1")
    assert sum(court["winners"]["zones"]) == 1
    assert sum(court["errors"]["zones"]) == 1
    assert sum(court["smash"]["zones"]) == 2

def test_the_last_games_with_each_partner_end_in_the_newest():
    assert player_page.last_together("P1") == {"P2": [True, True]}
    assert player_page.last_together("P1", count=1) == {"P2": [True]}
    assert player_page.last_together("P3") == {"P4": [False], "P5": [False]}

def test_the_last_games_have_the_score_from_the_players_side():
    newest, oldest = player_page.last_games("P1")
    assert newest == {"match": "G2", "date": "2026-09-01", "won": True, "score": "4-6 6-3 7-5",
                      "partners": ["P2"], "opponents": ["P3", "P5"]}
    assert oldest["score"] == "6-4 6-3"

def test_a_player_without_shots_still_has_a_page():
    page = player_page.page_data("P4")
    assert page["shots"] == []
    assert page["ball_kmh"] is None
    assert sum(page["court"]["all"]["squares"]) == 0

def test_an_unknown_player_is_an_error():
    with pytest.raises(ValueError, match="There is no player P9"):
        player_page.page_data("P9")

def test_the_page_opens():
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not app.exception
    assert not app.error

def test_without_data_the_page_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert app.title[0].value == "Players"
    assert "could not be read" in app.error[0].value

def test_the_dots_are_where_the_last_winners_and_errors_were_hit():
    assert player_page.last_dots("P1") == {"winners": [[0.1, 0.2]], "errors": [[-4.0, 9.0]]}
    assert player_page.last_dots("P1", count=1) == {"winners": [], "errors": []}  # only G2, the newest

def test_the_season_change_compares_the_two_halves():
    change = player_page.season_change("P1")
    assert (change["points_before"], change["points_after"]) == (50.0, 100.0)
    assert change["better"] is None and change["worse"] is None  # too few shots to judge

@pytest.mark.parametrize("account, mine", [
    ({"player": "P1"}, True), ({"player": "P2"}, False), (None, False)])
def test_the_link_to_the_coach_is_only_for_the_player_of_the_page(monkeypatch, account, mine):
    sent = []
    monkeypatch.setattr(draw, "draw", lambda name, data, key: sent.append(data))
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state["account"], app.session_state["players_name"] = account, "P1"
    app.run()
    assert not app.exception
    assert (sent[-1]["player"]["name"], sent[-1]["mine"]) == ("P1", mine)

@pytest.mark.parametrize("me, chosen, opens", [
    ("Ana", None, None), ("Ana", "P2", "P2"),  # a new player sees another one only after choosing
    (None, None, "P1"), ("P2", "P2", "P2")])
def test_a_new_player_chooses_who_to_see(monkeypatch, me, chosen, opens):
    sent = []
    monkeypatch.setattr(draw, "draw", lambda name, data, key: sent.append(data))
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state["me"], app.session_state["players_name"] = me, chosen
    app.run()
    assert not app.exception
    assert (sent[-1]["player"] and sent[-1]["player"]["name"]) == opens
