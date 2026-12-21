"""data.py reads the four tables and never the answers. A small Excel file: no real data needed."""
import pandas as pd
import pytest

from padelbuddy import config, data


@pytest.fixture
def games_file(tmp_path, monkeypatch):
    path = tmp_path / "dados_simulados.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"relatorio": ["SIM001"], "x": [None], "y": [None]}).to_excel(
            writer, sheet_name="jogos", index=False
        )
        for name in ["jogadores", "rallies", "pancadas"]:
            pd.DataFrame({"relatorio": ["SIM001"]}).to_excel(writer, sheet_name=name, index=False)
        pd.DataFrame({"jogador": ["S01"], "ponto_fraco": ["backhand"]}).to_excel(
            writer, sheet_name="jogadores_simulados", index=False
        )
    monkeypatch.setattr(config, "GAMES_FILE", path)
    data.load.cache_clear()
    yield path
    data.load.cache_clear()


def test_loads_the_four_tables_and_not_the_answers(games_file):
    assert list(data.load()) == ["jogos", "jogadores", "rallies", "pancadas"]


def test_the_empty_columns_are_dropped(games_file):
    assert list(data.table("jogos").columns) == ["relatorio"]


def test_an_unknown_table_names_the_allowed_ones(games_file):
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, rallies, pancadas"):
        data.table("jogadores_simulados")


def test_a_missing_file_says_where_to_put_it(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    data.load.cache_clear()
    with pytest.raises(FileNotFoundError, match="data/ folder"):
        data.load()
