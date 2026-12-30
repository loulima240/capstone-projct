"""Tests the calculated columns with one small game, without the real data."""
import pandas as pd
import pytest

from padelbuddy import config, data, features


@pytest.fixture(autouse=True)
def one_game(tmp_path, monkeypatch):
    # In G1, player1 and player2 (team 1) win 2 points, and player3 and player4 (team 2) win 1.
    tables = {
        "jogos": pd.DataFrame({"relatorio": ["G1"], "data": pd.to_datetime(["2026-03-01"])}),
        "jogadores": pd.DataFrame({"relatorio": ["G1"] * 4,
                                   "lugar": ["player1", "player2", "player3", "player4"],
                                   "jogador": ["P1", "P2", "P3", "P4"], "distancia": [500.0] * 4,
                                   "min_rally": [10.0] * 4}),
        "rallies": pd.DataFrame({"relatorio": ["G1"] * 3, "equipa_ganha": [1, 1, 2]}),
        "pancadas": pd.DataFrame({"relatorio": ["G1"], "jogador": ["P1"], "pancada": ["smash"],
                                  "erro": [False], "winner": [True], "velocidade_bola_kmh": [80.0],
                                  "adversario_atras": [None]}),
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


def test_the_sets_decide_when_the_data_has_them(monkeypatch):
    tables = {name: frame.copy() for name, frame in data.load().items()}
    tables["jogos"]["sets_1"], tables["jogos"]["sets_2"] = 1, 2  # team 1 won more points, team 2 the sets
    monkeypatch.setattr(data, "table", lambda name: tables[name])
    features.tables.cache_clear()
    assert features.table("jogos").iloc[0]["vencedor"] == 2
    assert not features.table("jogadores").set_index("jogador").loc["P1", "ganhou"]


def test_a_game_with_the_sets_tied_has_no_winner(monkeypatch):
    tables = {name: frame.copy() for name, frame in data.load().items()}
    tables["jogos"]["sets_1"], tables["jogos"]["sets_2"] = 1, 1
    monkeypatch.setattr(data, "table", lambda name: tables[name])
    features.tables.cache_clear()
    assert features.table("jogos").iloc[0]["vencedor"] == 0
