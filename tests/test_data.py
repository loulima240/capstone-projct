"""Tests that data.py reads the games and returns the totals. It uses a small Excel file, not the real
data."""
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
                                  "winner": [False, True, False], "velocidade_bola_kmh": [80.0, None, 30.0],
                                  "adversario_atras": [False, None, True]}),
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
    assert (smash["respostas"], smash["respostas_atras"]) == (1, 0)  # one next shot missing


def test_an_unknown_table_names_the_allowed_ones(games_file):
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, pontos, pancadas_por_tipo"):
        data.table("other")


def test_without_games_the_error_says_where_they_are(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    with pytest.raises(FileNotFoundError, match="MONGODB_URI"):
        data.load()


class Collection:
    """The two methods of a MongoDB collection that data.py uses."""

    def __init__(self, rows=(), counted=()):
        self.rows, self.counted, self.asked = list(rows), list(counted), []

    def find(self, query, columns):
        return self.rows

    def aggregate(self, pipeline):
        self.asked.append(pipeline)
        return self.counted


@pytest.fixture
def database(monkeypatch):
    points = {"relatorio": "G001", "equipa_ganha": 1, "pontos": 2}
    collections = {"jogos": Collection([{"relatorio": "G001"}]),
                   "jogadores": Collection([{"jogador": "P01"}]),
                   "rallies": Collection(counted=[points]),
                   "pancadas": Collection(counted=[{"pancadas": 3}]),
                   "pontos": Collection([points]), "pancadas_por_tipo": Collection()}
    monkeypatch.setattr(data.store, "database", lambda: collections)
    return collections


def test_saved_totals_are_read_and_missing_ones_are_counted(database):
    tables = data.from_mongodb()
    assert list(tables) == data.TABLES
    assert tables["pontos"]["pontos"].tolist() == [2] and database["rallies"].asked == []
    assert tables["pancadas_por_tipo"]["pancadas"].tolist() == [3]
    assert database["pancadas"].asked == [data.SHOTS]


def test_saving_the_totals_never_writes_over_the_raw_tables(database):
    data.save_totals()
    assert database["rallies"].asked[0][-1] == {"$out": "pontos"}
    assert database["pancadas"].asked[0][-1] == {"$out": "pancadas_por_tipo"}
