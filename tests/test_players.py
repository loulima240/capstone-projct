"""The Players page on two small games: no real data, no key, no network."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "players.py")
SEATS = ["player1", "player2", "player3", "player4"]


@pytest.fixture(autouse=True)
def two_games(tmp_path, monkeypatch):
    # G1 in March: P1+P2 beat P3+P4, 2 points to 1. G2 in September: P1+P3 lose to P2+P5, 0 to 1.
    # So P1 has two months, P4 and P5 only one, P1 has shots with errors and P3 one lob.
    line_ups = {"G1": ["P1", "P2", "P3", "P4"], "G2": ["P1", "P3", "P2", "P5"]}
    tables = {
        "jogos": pd.DataFrame({"relatorio": ["G1", "G2"],
                               "data": pd.to_datetime(["2026-03-01", "2026-09-01"])}),
        "jogadores": pd.DataFrame([
            {"relatorio": game, "lugar": seat, "jogador": player, "lado": "left", "distancia": 1000.0,
             "min_rally": 25.0, "velocidade_media": 5.0, "velocidade_max": 15.0,
             "net": 0.4, "transition": 0.1, "back": 0.5}
            for game, players in line_ups.items() for seat, player in zip(SEATS, players, strict=True)]),
        "rallies": pd.DataFrame({"relatorio": ["G1", "G1", "G1", "G2"], "equipa_ganha": [1, 1, 2, 2]}),
        "pancadas": pd.DataFrame({
            "relatorio": ["G1", "G1", "G2", "G1"], "jogador": ["P1", "P1", "P1", "P3"],
            "pancada": ["forehand_volley", "forehand_volley", "smash", "forehand_lob"],
            "erro": [False, True, True, False], "winner": [True, False, False, False],
            "velocidade_bola_kmh": [80.0, 70.0, 40.0, 30.0]}),
    }
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in tables.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    features.tables.cache_clear()
    yield
    data.load.cache_clear()
    features.tables.cache_clear()


def open_page():
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not app.exception
    return app


def metrics(app):
    return {metric.label: metric.value for metric in app.metric}


def test_the_first_player_is_shown():
    app = open_page()
    assert app.selectbox[0].options[0] == "P1 (games: 2)"
    assert metrics(app) == {"Usual side": "Left", "Games": "2", "Games won": "1", "Points won": "33.3%"}


def test_the_shots_and_partners_tables():
    shots, partners = [table.value for table in open_page().dataframe]
    assert list(shots["shot_type"]) == ["Forehand volley", "Smash"]
    assert list(shots["error_pct"]) == [50.0, 100.0]
    assert list(partners["partner"]) == ["P2", "P3"]


def test_two_months_show_the_change_over_time():
    captions = [caption.value for caption in open_page().caption]
    assert "Shots that ended in an error, each month." in captions


def test_a_shot_nobody_misses_is_explained():
    app = open_page()
    text = "No bar: the data has no errors by any player on Forehand lob."
    assert text not in [caption.value for caption in app.caption]
    app.selectbox[0].select("P3").run()
    assert not app.exception
    assert text in [caption.value for caption in app.caption]


def test_choosing_a_player_with_one_game_and_no_shots():
    app = open_page()
    app.selectbox[0].select("P4").run()
    assert not app.exception
    assert metrics(app)["Games"] == "1"
    messages = [info.value for info in app.info]
    assert messages[0] == "No shots recorded for this player."
    assert "only one month" in messages[1]


def test_two_months_without_shots_show_only_the_points():
    app = open_page()
    app.selectbox[0].select("P2").run()
    assert not app.exception
    captions = [caption.value for caption in app.caption]
    assert "Points won by the player's team, average of each month's games." in captions
    assert "Shots that ended in an error, each month." not in captions


def test_without_data_the_page_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    app = open_page()
    assert app.title[0].value == "Players"
    assert "could not be read" in app.error[0].value
    assert not app.metric
