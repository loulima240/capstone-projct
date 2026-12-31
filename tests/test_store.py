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

def check_what_each_person_keeps(plans, chats):
    first, hers = plans.add({"player": "P1", "plan": "Lob"}), plans.add({"player": "P2", "plan": "Smash"})
    plans.delete(first["id"], "P2")  # the wrong player deletes nothing
    assert plans.all("P1") == [first] and plans.get(first["id"], "P2") is None
    chat = {"id": "a", "player": "P1", "title": "Hello", "messages": [{"role": "user", "content": "Hello"}]}
    chats.save({**chat, "messages": []})
    chats.save(chat)  # replaces the first one
    assert chats.get("a", "P1") == chat and chats.get("a", "P2") is None
    assert chats.titles("P1") == [{"id": "a", "player": "P1", "title": "Hello"}]
    chats.rename("P1", "P3")
    plans.rename("P1", "P3")
    assert chats.get("a", "P3")["title"] == "Hello" and plans.all("P1") == []
    chats.remove("P3")
    plans.remove("P3")
    assert chats.titles("P3") == [] and plans.all("P2") == [hers]

def test_plans_and_conversations_belong_to_one_player(tmp_path):
    check_what_each_person_keeps(store.FilePlans(tmp_path / "plans.json"),
                                 store.FileChats(tmp_path / "chats.json"))

def test_make_goals_uses_the_file_without_mongodb(monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    assert isinstance(store.make_goals(), store.FileGoals)

@pytest.mark.skipif(not TEST_URI, reason="no MONGODB_TEST_URI")
def test_the_mongodb_store():
    db = MongoClient(TEST_URI, serverSelectionTimeoutMS=5000)["padelbuddy_test"]
    try:
        check_the_four_operations(store.MongoGoals(db))
        check_what_each_person_keeps(store.MongoPlans(db), store.MongoChats(db))
    finally:
        for name in ("goals", "plans", "chats", "ids"):
            db[name].drop()

def test_a_signed_in_player_only_finds_their_own_goals(offline):
    everyone = store.make_goals()
    mine, other = [everyone.add_goal({"player": player, "goal": "Lobs"}) for player in ("P07", "P01")]
    own = store.OwnGoals("P07")
    own.delete_goal(other["id"])
    assert own.all_goals() == [mine] and own.get_goal(other["id"]) is None
    assert everyone.all_goals() == [mine, other]
    own.delete_goal(mine["id"])
    assert everyone.all_goals() == [other]

def test_the_goals_of_a_visit_are_never_saved(offline):
    visit = store.VisitGoals()
    check_the_four_operations(visit)
    visit.add_goal({"player": "P1", "goal": "More lobs"})
    assert store.make_goals().all_goals() == store.VisitGoals().all_goals() == []
