"""The Players page on two small games: no real data, no key, no network."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "players.py")
SEATS = ["player1", "player2", "player3", "player4"]


def shot(game, player, kind, erro):
    return {"relatorio": game, "jogador": player, "pancada": kind, "erro": erro, "winner": False,
            "velocidade_bola_kmh": 50.0}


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
        "pancadas": pd.DataFrame(
            [shot("G1", "P1", "forehand_volley", erro=i < 10) for i in range(20)]
            + [shot("G1", "P3", "forehand_volley", erro=False) for i in range(20)]
            + [shot("G1", "P3", "backhand", erro=i < 1) for i in range(20)]
            + [shot("G1", "P3", "overhead", erro=i < 2) for i in range(20)]
            + [shot("G1", "P3", "forehand_lob", erro=False) for i in range(20)]
            + [shot("G2", "P5", kind, erro=i < 10) for kind in ("backhand", "overhead") for i in range(20)]
            + [shot("G2", "P1", "smash", erro=True)]),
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


def test_the_strongest_shots_and_what_to_practise():
    app = open_page()
    assert "No shot stands out" in app.success[0].value
    assert "**Forehand volley**: 50.0% errors (all: 25.0%)" in app.warning[0].value
    assert "Smash" not in app.warning[0].value  # played once: too few to judge
    app.selectbox[0].select("P3").run()
    assert "**Forehand volley**: 0.0% errors (all: 25.0%)" in app.success[0].value


def test_a_player_better_than_average_on_every_shot_still_has_one_to_practise():
    app = open_page()
    app.selectbox[0].select("P3").run()
    text = app.warning[0].value
    assert "No shot is worse than average." in text
    assert "**Overhead**: 10.0% errors (all: 30.0%)" in text  # their highest error_vs_average
    assert text.count("- **") == 1


def test_no_best_partner_with_too_few_games():
    assert not [info for info in open_page().info if "Best partner" in info.value]


def test_two_months_show_the_change_over_time():
    texts = [text.value for text in open_page().markdown]
    assert "**Shots that ended in an error, month by month.** Lower is better." in texts


def test_a_shot_nobody_misses_is_explained():
    app = open_page()
    app.selectbox[0].select("P3").run()
    assert not app.exception
    assert any(caption.value.endswith("no errors by any player: Forehand lob.") for caption in app.caption)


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
    texts = [text.value for text in app.markdown]
    assert "**Points won, month by month.** Higher is better." in texts
    assert "**Shots that ended in an error, month by month.** Lower is better." not in texts


def test_without_data_the_page_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    app = open_page()
    assert app.title[0].value.startswith("Players")
    assert "could not be read" in app.error[0].value
    assert not app.metric
