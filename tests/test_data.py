"""data.py reads the games and returns the totals. A small Excel file: no real data needed."""
import pandas as pd
import pytest

from padelbuddy import config, data


@pytest.fixture
def games_file(tmp_path, monkeypatch):
    sheets = {
        "jogos": pd.DataFrame({"relatorio": ["G001"]}),
        "jogadores": pd.DataFrame({"relatorio": ["G001"], "jogador": ["P01"]}),
        "rallies": pd.DataFrame({"relatorio": ["G001"] * 3, "equipa_ganha": [1, 1, 2]}),
        "pancadas": pd.DataFrame({"relatorio": ["G001"] * 3, "jogador": ["P01"] * 3,
                                  "pancada": ["smash", "smash", "lob"], "erro": [True, False, False],
                                  "winner": [False, True, False], "velocidade_bola_kmh": [80.0, None, 30.0]}),
        "other": pd.DataFrame({"jogador": ["P01"], "nota": ["x"]}),
    }
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    yield path
    data.load.cache_clear()


def test_loads_the_tables_and_nothing_else(games_file):
    assert list(data.load()) == ["jogos", "jogadores", "pontos", "pancadas_por_tipo"]


def test_points_are_counted_per_game_and_team(games_file):
    points = data.table("pontos").set_index("equipa_ganha")["pontos"]
    assert points.to_dict() == {1: 2, 2: 1}


def test_shots_are_counted_per_game_player_and_type(games_file):
    smash = data.table("pancadas_por_tipo").set_index("pancada").loc["smash"]
    assert (smash["pancadas"], smash["erros"], smash["winners"]) == (2, 1, 1)
    assert (smash["velocidade_total"], smash["com_velocidade"]) == (80.0, 1)  # one speed missing


def test_an_unknown_table_names_the_allowed_ones(games_file):
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, pontos, pancadas_por_tipo"):
        data.table("other")


def test_a_missing_file_says_where_to_put_it(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    with pytest.raises(FileNotFoundError, match="data/ folder"):
        data.load()
