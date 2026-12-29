"""Tests what the Players page shows about one player, without real data, a key or network."""
import pandas as pd
import pytest

from padelbuddy import features, player_summary


def shot(kind, ratio, shots=20):
    return {"shot_type": kind, "shots": shots, "error_vs_average": ratio}


def test_the_usual_side_and_the_numbers_of_each_month(monkeypatch):
    # Two games in March and one in April, the last one without shots.
    dates = pd.to_datetime(["2026-03-01", "2026-03-20", "2026-04-02"])
    tables = {
        "jogadores": pd.DataFrame({"jogador": ["P1"] * 3, "lado": ["right", "left", "left"], "data": dates,
                                   "pct_pontos": [40.0, 60.0, 55.0]}),
        "pancadas_por_tipo": pd.DataFrame({"jogador": ["P1", "P1", "P2"], "data": dates,
                                           "pancadas": [10, 30, 5], "erros": [4, 2, 5]}),
    }
    monkeypatch.setattr(features, "table", tables.get)
    assert player_summary.usual_side("P1") == "left"
    months = player_summary.by_month("P1")
    assert list(months.index) == ["2026-03", "2026-04"]
    assert list(months["points_won_pct"]) == [50.0, 55.0]
    assert months.loc["2026-03", "error_pct"] == pytest.approx(15.0)  # 6 errors in 40 shots
    assert pd.isna(months.loc["2026-04", "error_pct"])


def test_the_strongest_shots_and_the_ones_to_practise():
    shots = [shot("smash", 1.2), shot("lob", None), shot("serve", 0.5), shot("overhead", 1.5),
             shot("backhand", 3.0, shots=19)]  # one shot short of being judged
    strong, weak = player_summary.strong_and_weak(shots)
    assert [s["shot_type"] for s in strong] == ["serve"]
    assert [s["shot_type"] for s in weak] == ["overhead", "smash"]


def test_a_strong_player_still_has_one_shot_to_practise():
    _, weak = player_summary.strong_and_weak([shot("smash", 0.4), shot("serve", 0.9), shot("overhead", 0.6)])
    assert [s["shot_type"] for s in weak] == ["serve"]
    assert player_summary.strong_and_weak([]) == ([], [])


def test_the_best_partner_needs_enough_games():
    partners = [{"partner": "P2", "games": 3, "won_points_pct": 51.0},
                {"partner": "P3", "games": 5, "won_points_pct": 55.0},
                {"partner": "P4", "games": 2, "won_points_pct": 90.0}]
    assert player_summary.best_partner(partners)["partner"] == "P3"
    assert player_summary.best_partner(partners[2:]) is None
