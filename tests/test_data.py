"""data.py reads the four tables and nothing else. A small Excel file: no real data needed."""
import pandas as pd
import pytest

from padelbuddy import config, data


@pytest.fixture
def games_file(tmp_path, monkeypatch):
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name in ["jogos", "jogadores", "rallies", "pancadas"]:
            pd.DataFrame({"relatorio": ["G001"]}).to_excel(writer, sheet_name=name, index=False)
        pd.DataFrame({"jogador": ["P01"], "nota": ["x"]}).to_excel(
            writer, sheet_name="other", index=False
        )
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    yield path
    data.load.cache_clear()


def test_loads_only_the_four_tables(games_file):
    assert list(data.load()) == ["jogos", "jogadores", "rallies", "pancadas"]


def test_an_unknown_table_names_the_allowed_ones(games_file):
    with pytest.raises(ValueError, match="Allowed: jogos, jogadores, rallies, pancadas"):
        data.table("other")


def test_a_missing_file_says_where_to_put_it(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(config, "MONGODB_URI", "")
    data.load.cache_clear()
    with pytest.raises(FileNotFoundError, match="data/ folder"):
        data.load()
