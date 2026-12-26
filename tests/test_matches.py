"""The Matches page on three small games: no real data, no key, no network."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features, match_summary

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "matches.py")
SEATS = ["player1", "player2", "player3", "player4"]


def shot(player, kind, erro=False, winner=False):
    return {"relatorio": "G1", "jogador": player, "pancada": kind, "erro": erro, "winner": winner,
            "velocidade_bola_kmh": 50.0}


@pytest.fixture(autouse=True)
def three_games(tmp_path, monkeypatch):
    # G1, the newest: P1+P2 beat P3+P4, 2 points to 1; P4 hits no shot. G2: P3+P5 beat P1+P2, 1 to 0.
    # G3, the oldest: P1+P2 and P3+P4 tie. Only G1 has shots.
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
            shot("P1", "smash", winner=True), shot("P1", "smash", winner=True), shot("P2", "backhand"),
            shot("P2", "backhand"), shot("P2", "backhand", erro=True),
            shot("P3", "backhand", erro=True), shot("P3", "backhand", erro=True),
            shot("P3", "backhand", erro=True), shot("P3", "forehand_lob")]),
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


def choose(app, box, option):
    app.selectbox[box].select(option).run()
    assert not app.exception
    return app


# ---------------------------------------------------------------- the numbers, in match_summary.py

def test_the_games_come_newest_first():
    assert list(match_summary.match_list()["relatorio"]) == ["G1", "G2", "G3"]


def test_the_shots_errors_and_winners_of_each_team():
    teams = match_summary.match_teams("G1")
    assert list(teams.loc[1]) == [5, 1, 2]  # shots, errors, winners
    assert list(teams.loc[2]) == [4, 3, 0]


def test_a_game_without_shots_has_zeros_for_both_teams():
    assert match_summary.match_teams("G2").to_numpy().sum() == 0


@pytest.mark.parametrize("column, backhand, smash", [("pancadas", [3, 3], [2, 0]), ("erros", [1, 3], [0, 0]),
                                                     ("winners", [0, 0], [2, 0])])
def test_the_shot_types_of_each_team_most_played_first(column, backhand, smash):
    types = match_summary.match_shot_types("G1", column)
    assert list(types.index) == ["backhand", "smash", "forehand_lob"]
    assert list(types.loc["backhand"]) == backhand
    assert list(types.loc["smash"]) == smash


# ---------------------------------------------------------------- the page

def test_the_newest_match_is_shown_first():
    app = open_page()
    assert app.selectbox[1].options[0] == "2026-09-01 18:30 · C1 · P1 & P2 vs P3 & P4"
    assert [metric.value for metric in app.metric] == ["2 points", "1 points"]
    assert app.success[0].value == "**P1 & P2 won.**"
    assert "Duration: 75 minutes · Court: K1 · Rallies: 3" in [caption.value for caption in app.caption]


def test_the_two_teams_compared_in_words():
    assert ("Next to **P3 & P4**, **P1 & P2** made 2 fewer errors (1 to 3) and 2 more winners (2 to 0)."
            in [text.value for text in open_page().markdown])


def test_the_table_has_the_four_players_even_without_shots():
    table = open_page().dataframe[0].value
    assert list(table["jogador"]) == ["P1", "P2", "P3", "P4"]
    assert list(table["erros"])[:3] == [0, 1, 3]
    assert pd.isna(table["erros"].iloc[3])


def test_choosing_what_the_shots_chart_shows():
    app = open_page()
    app.radio[0].set_value("Shots").run()
    assert not app.exception


def test_only_the_matches_of_one_player():
    app = choose(open_page(), 0, "P5")
    assert app.selectbox[1].options == ["2026-05-01 09:00 · C2 · P1 & P2 vs P3 & P5"]
    assert app.success[0].value == "**P3 & P5 won.**"


def test_a_match_without_shots_shows_only_the_result():
    app = choose(open_page(), 1, "G2")
    assert app.info[0].value.startswith("No shots recorded for this match")
    assert not app.tabs


def test_a_tie_has_no_winner():
    app = choose(open_page(), 1, "G3")
    assert "A tie" in app.info[0].value
    assert not app.success


def test_without_data_the_page_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    app = open_page()
    assert app.title[0].value == "Matches"
    assert "could not be read" in app.error[0].value
    assert not app.metric
