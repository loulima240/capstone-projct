"""Tests names.py, which has one fixed name for each code, and finds the code from the name."""
from padelbuddy import names, store
from tests.test_tools import run, two_games  # noqa: F401  (the two small games)


def test_there_are_80_different_players_with_different_first_names():
    assert list(names.NAMES) == [f"P{number:02d}" for number in range(1, 81)]
    assert len({name.split()[0] for name in names.NAMES.values()}) == 80


def test_a_code_or_a_full_name_gives_the_code():
    assert [names.code(text) for text in ("P04", "p04", "Lídia Campos", " lidia campos ")] == ["P04"] * 4


def test_anything_else_stays_as_it_was():
    assert names.code("João") == names.name("João") == "João"  # a new player, saved by name
    assert names.code("Lídia") == "Lídia"  # it can also be a new player, so the coach looks in list_players


def test_a_goal_asked_by_name_is_saved_with_the_code(monkeypatch):
    monkeypatch.setitem(names.NAMES, "P1", "Test Player")
    saved = run("add_goal", {"player": "Test Player", "goal": "Lob deeper"})["saved"]
    assert (saved["player"], saved["name"]) == ("P1", "Test Player")
    assert store.make_goals().all_goals()[0]["player"] == "P1"
    assert run("player_shots", {"player": "test player"})["games"] == 2
