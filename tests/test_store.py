"""Tests where the goals are saved. The file version always runs, and the MongoDB one only if
MONGODB_TEST_URI is set (Week 10). It uses a database of its own, never the real one."""
import os

import pytest
from pymongo import MongoClient

from padelbuddy import config, store

TEST_URI = os.getenv("MONGODB_TEST_URI", "")

def check_the_four_operations(goals):
    first = goals.add_goal({"player": "P1", "goal": "Fewer smash errors"})
    assert goals.get_goal(first["id"]) == first
    goals.delete_goal(first["id"])
    assert goals.get_goal(first["id"]) is None
    second = goals.add_goal({"player": "P1", "goal": "More lobs"})
    assert second["id"] > first["id"]  # ids are never used twice
    assert second in goals.all_goals()
    goals.delete_goal(second["id"])

def test_the_file_store(tmp_path):
    check_the_four_operations(store.FileGoals(tmp_path / "goals.json"))

def test_a_new_file_starts_empty_and_a_broken_one_says_what_to_do(tmp_path):
    store.FileFriends(tmp_path / "one.json").add("P1", "P2")
    assert store.FileFriends(tmp_path / "two.json").friends("P1") == []  # nothing from the other file
    (tmp_path / "results.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="results.json is not valid JSON"):
        store.FileResults(tmp_path / "results.json").all_results()

def test_a_saved_result_can_be_corrected_and_deleted(tmp_path):
    results = store.FileResults(tmp_path / "results.json")
    first = results.add_result({"player": "Ana", "score": "6-4 6-4", "won": True})
    results.add_result({"player": "Ana", "score": "1-6 1-6", "won": False})
    results.update_result(first["id"], {"score": "4-6 4-6", "won": False})
    results.delete_result(2)
    assert results.all_results() == [{"id": 1, "player": "Ana", "score": "4-6 4-6", "won": False}]

def test_make_goals_uses_the_file_without_mongodb(monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    assert isinstance(store.make_goals(), store.FileGoals)

@pytest.mark.skipif(not TEST_URI, reason="no MONGODB_TEST_URI")
def test_the_mongodb_store():
    db = MongoClient(TEST_URI, serverSelectionTimeoutMS=5000)["padelbuddy_test"]
    try:
        check_the_four_operations(store.MongoGoals(db))
    finally:
        db["goals"].drop()
        db["ids"].drop()
