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
                                   "min_rally": [10.0] * 4}),
        "rallies": pd.DataFrame({"relatorio": ["G1"] * 3, "equipa_ganha": [1, 1, 2]}),
        "pancadas": pd.DataFrame({"relatorio": ["G1"] * 3, "bloco": ["b1"] * 3,
                                  "lugar": ["player1", "player3", "player1"],
                                  "rally": ["rally0", "rally0", "rally1"], "ordem": [1, 2, 1]}),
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


def test_the_last_shot_of_each_rally():
    assert list(features.table("pancadas")["ultima"]) == [False, True, True]


def test_an_unknown_table_names_the_allowed_ones():
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, pancadas"):
        features.table("rallies")
