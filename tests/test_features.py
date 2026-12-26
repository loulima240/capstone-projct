"""The computed columns, on one small game: no real data needed."""
import pandas as pd
import pytest

from padelbuddy import config, data, features


@pytest.fixture(autouse=True)
def one_game(tmp_path, monkeypatch):
    # G1: player1 + player2 (team 1) win 2 points, player3 + player4 (team 2) win 1.
    tables = {
        "jogos": pd.DataFrame({"relatorio": ["G1"], "data": pd.to_datetime(["2026-03-01"])}),
        "jogadores": pd.DataFrame({"relatorio": ["G1"] * 4,
                                   "lugar": ["player1", "player2", "player3", "player4"],
                                   "jogador": ["P1", "P2", "P3", "P4"], "distancia": [500.0] * 4,
                                   "min_rally": [10.0] * 4,
                                   "lado": ["left", "right"] * 2}),
        "rallies": pd.DataFrame({"relatorio": ["G1"] * 3, "equipa_ganha": [1, 1, 2]}),
        "pancadas": pd.DataFrame({"relatorio": ["G1"], "jogador": ["P1"], "pancada": ["smash"],
                                  "erro": [False], "winner": [True], "velocidade_bola_kmh": [80.0]}),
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


def test_the_points_and_the_winner_of_each_game():
    game = features.table("jogos").iloc[0]
    assert (game["pontos_1"], game["pontos_2"], game["vencedor"]) == (2, 1, 1)


def test_each_player_has_a_team_a_share_of_points_and_a_result():
    players = features.table("jogadores").set_index("jogador")
    assert players.loc["P1", "equipa"] == 1 and players.loc["P3", "equipa"] == 2
    assert players.loc["P1", "pct_pontos"] == pytest.approx(66.7, 0.01)
    assert players.loc["P1", "ganhou"] and not players.loc["P3", "ganhou"]
    assert players.loc["P1", "metros_por_minuto"] == 50.0


def test_the_shot_totals_carry_the_date():
    assert str(features.table("pancadas_por_tipo")["data"].iloc[0].date()) == "2026-03-01"


def test_an_unknown_table_names_the_allowed_ones():
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, pancadas_por_tipo"):
        features.table("pontos")


def test_the_usual_side_and_the_numbers_of_each_month():
    assert features.usual_side("P1") == "left"
    month = features.by_month("P1").loc["2026-03"]
    assert month["points_won_pct"] == pytest.approx(66.7, 0.01)
    assert month["error_pct"] == 0


def shot(kind, ratio, shots=20):
    return {"shot_type": kind, "shots": shots, "error_vs_average": ratio}


def test_the_strongest_shots_and_the_ones_to_practise():
    shots = [shot("smash", 1.2), shot("lob", None), shot("serve", 0.5), shot("overhead", 1.5),
             shot("backhand", 3.0, shots=19)]  # one shot short of being judged
    strong, weak = features.strong_and_weak(shots)
    assert [s["shot_type"] for s in strong] == ["serve"]
    assert [s["shot_type"] for s in weak] == ["overhead", "smash"]


def test_a_strong_player_still_has_one_shot_to_practise():
    _, weak = features.strong_and_weak([shot("smash", 0.4), shot("serve", 0.9), shot("overhead", 0.6)])
    assert [s["shot_type"] for s in weak] == ["serve"]
    assert features.strong_and_weak([]) == ([], [])


def test_the_best_partner_needs_enough_games():
    partners = [{"partner": "P2", "games": 3, "won_points_pct": 51.0},
                {"partner": "P3", "games": 5, "won_points_pct": 55.0},
                {"partner": "P4", "games": 2, "won_points_pct": 90.0}]
    assert features.best_partner(partners)["partner"] == "P3"
    assert features.best_partner(partners[2:]) is None
