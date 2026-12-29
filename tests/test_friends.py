"""Tests the friends, which includes the link, who is online and what is deleted when a player leaves."""
import datetime

import pytest
from test_accounts import ANA, RUI, offline, open_tab  # noqa: F401  offline: files in a folder of the test

from padelbuddy import accounts, club_page, config, friends, store
from web import visitor


@pytest.fixture
def two():
    return accounts.sign_up(ANA), accounts.sign_up(RUI)


def later(monkeypatch, **time):
    moment = accounts.now() + datetime.timedelta(**time)
    monkeypatch.setattr(friends, "now", lambda: moment)


def test_who_says_yes_to_a_link_is_a_friend_both_ways_and_only_once(two):
    code = friends.link_code("Ana Silva")
    assert friends.host(code) == "Ana Silva"
    assert friends.accept(code, "Rui Sousa") == "Ana Silva"
    friends.accept(friends.link_code("Rui Sousa"), "Ana Silva")  # they were friends already
    assert list(friends.of("Ana Silva")) == ["Rui Sousa"] and list(friends.of("Rui Sousa")) == ["Ana Silva"]
    assert len(store.make_friends().read()["friends"]) == 1


def test_nobody_is_their_own_friend_and_an_invented_link_does_nothing(two):
    assert friends.accept(friends.link_code("Ana Silva"), "Ana Silva") is None
    for code in ("invented", None, ""):
        assert friends.accept(code, "Rui Sousa") is None
    assert friends.of("Ana Silva") == {} == friends.of("Rui Sousa")


def test_a_link_works_for_a_week_and_a_new_one_does_not_end_it(two, monkeypatch):
    code = friends.link_code("Ana Silva")
    assert friends.link_code("Ana Silva") == code
    later(monkeypatch, days=2)
    assert friends.link_code("Ana Silva") != code and friends.host(code) == "Ana Silva"
    later(monkeypatch, days=9)
    assert friends.host(code) is None


def test_a_friend_is_online_for_two_minutes(two, monkeypatch):
    friends.accept(friends.link_code("Ana Silva"), "Rui Sousa")
    assert friends.of("Ana Silva") == {"Rui Sousa": False}
    friends.here("Rui Sousa")
    assert friends.of("Ana Silva") == {"Rui Sousa": True}
    later(monkeypatch, minutes=3)
    assert friends.of("Ana Silva") == {"Rui Sousa": False}


def test_using_the_site_is_being_online_until_signing_out(two, monkeypatch):
    friends.accept(friends.link_code("Ana Silva"), "Rui Sousa")
    open_tab(two[1], monkeypatch)
    visitor.here()
    assert friends.of("Ana Silva") == {"Rui Sousa": True}
    visitor.leave()
    assert friends.of("Ana Silva") == {"Rui Sousa": False}


@pytest.fixture
def club(two, monkeypatch):
    friends.accept(friends.link_code("Ana Silva"), "Rui Sousa")
    friends.here("Rui Sousa")
    monkeypatch.setattr(club_page, "card", lambda player, saved: {
        "player": player, "side": "both", "mood": "friendly", "about": "", "free": [], "level": None,
        **saved.get(player, {})})
    monkeypatch.setattr(club_page, "games_together", lambda player: {})


def test_only_friends_see_who_is_online(club):
    [friend] = club_page.page_data("Ana Silva")["friends"]
    assert friend["player"] == "Rui Sousa" and friend["online"]
    for other in (club_page.page_data(None), club_page.page_data("P07")):
        assert other["friends"] == [] and "online" not in str(other)
    assert club_page.page_data(None)["link"] is None


def test_removing_a_friend_is_for_both(club):
    assert club_page.act("P07", {"do": "unfriend", "player": "Rui Sousa"}) is None  # not a friend of P07
    assert friends.of("Ana Silva")
    club_page.act("Rui Sousa", {"do": "unfriend", "player": "Ana Silva"})
    assert friends.of("Ana Silva") == {} == friends.of("Rui Sousa")
    assert club_page.act("Ana Silva", {"do": "unfriend", "player": {"$ne": 1}}).startswith("Check the player")


def test_friends_and_links_follow_the_account_to_its_new_player(two):
    code = friends.link_code("Ana Silva")
    friends.accept(code, "Rui Sousa")
    accounts.play_as(two[0], "P07")
    assert list(friends.of("Rui Sousa")) == ["P07"] and friends.host(code) == "P07"


def test_nothing_of_a_deleted_account_stays(two):
    code = friends.link_code("Ana Silva")
    friends.accept(code, "Rui Sousa")
    friends.here("Ana Silva")
    accounts.delete(two[0])
    assert friends.of("Rui Sousa") == {} and friends.host(code) is None
    assert "Ana Silva" not in (config.DATA_DIR / "friends.json").read_text(encoding="utf-8")
