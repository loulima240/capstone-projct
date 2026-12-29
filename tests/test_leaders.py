"""Tests the table of leaders with three players, without the real data."""
import pandas as pd
import pytest

from padelbuddy import features, leaders


@pytest.fixture(autouse=True)
def season(monkeypatch):
    # A and B play two games and C only one. B never makes an error.
    tables = {
        "jogadores": pd.DataFrame({
            "relatorio": ["G1", "G2", "G1", "G2", "G1"], "jogador": ["A", "A", "B", "B", "C"],
            "pct_pontos": [60.0, 50.0, 40.0, 50.0, 90.0], "ganhou": [True, False, False, False, True],
            "metros_por_minuto": [30.0, 32.0, 40.0, 42.0, 99.0]}),
        "pancadas_por_tipo": pd.DataFrame({
            "jogador": ["A", "A", "B"], "pancadas": [10, 10, 5], "winners": [3, 1, 2], "erros": [1, 1, 0]}),
        "jogos": pd.DataFrame({"pontos_1": [60, 50], "pontos_2": [40, 50]}),
    }
    monkeypatch.setattr(features, "table", tables.get)
    monkeypatch.setattr(leaders, "MIN_GAMES", 2)


def test_each_metric_has_its_own_order_and_few_games_do_not_count():
    assert leaders.leaders("points") == [{"player": "A", "games": 2, "value": "55.0"},
                                         {"player": "B", "games": 2, "value": "45.0"}]
    assert [row["player"] for row in leaders.leaders("distance")] == ["B", "A"]


def test_winners_per_error_leaves_out_who_has_no_errors():
    assert leaders.leaders("winners") == [{"player": "A", "games": 2, "value": "2.00"}]


def test_a_players_place_and_the_totals():
    assert leaders.rank("B") == {"place": 2, "of": 2}
    assert leaders.rank("C") is None
    assert leaders.season_totals() == {"players": 3, "matches": 2, "points": 200, "shots": 25}
