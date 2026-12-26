"""The goal stores. The file store always; the MongoDB store only when MONGODB_URI is set (Week 10)."""
import pytest

from padelbuddy import config, store


def check_the_four_operations(goals):
    first = goals.add_goal({"player": "P1", "goal": "Fewer smash errors"})
    assert goals.get_goal(first["id"]) == first
    goals.delete_goal(first["id"])
    assert goals.get_goal(first["id"]) is None
    second = goals.add_goal({"player": "P1", "goal": "More lobs"})
    assert second["id"] > first["id"]  # never reused
    assert second in goals.all_goals()
    goals.delete_goal(second["id"])


def test_the_file_store(tmp_path):
    check_the_four_operations(store.FileGoals(tmp_path / "goals.json"))


def test_make_store_uses_the_file_without_mongodb(monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    assert isinstance(store.make_store(), store.FileGoals)


@pytest.mark.skipif(not config.MONGODB_URI, reason="no MONGODB_URI in .env")
def test_the_mongodb_store():
    check_the_four_operations(store.MongoGoals(store.database()))
