"""Tests the points: what gives them, that nothing counts twice, and the prizes."""
import datetime

import pytest
from test_accounts import ANA, RUI, open_tab
from test_help import TOURS

from padelbuddy import accounts, club_page, config, points, results_page, store
from web import draw, visitor

pytestmark = pytest.mark.usefixtures("offline")

GAME = {"do": "open", "day": str(datetime.date.today() + datetime.timedelta(days=1)), "time": "19:30",
        "place": "Club A", "note": "", "mood": "friendly", "seat": 0}

@pytest.fixture
def ana():
    return accounts.sign_up(ANA)

def give(player, amount):
    store.make_points().add({"player": player, "what": "all tours", "points": amount, "day": "2026-12-31"})

def last_game():
    return store.make_club().games()[-1]["id"]

def test_the_tours_and_the_looks_are_the_ones_of_the_site():
    assert list(points.TOURS) == list(TOURS)
    style = (draw.WEB / "style.css").read_text(encoding="utf-8")
    assert all(f".look-{prize} " in style for prize in points.CARDS)

def test_each_tour_counts_once_and_seeing_all_gives_more(ana):
    points.saw_tours("Ana Silva", ["Club", "Club", "Invented"])
    points.saw_tours("Ana Silva", ["Club"])
    assert points.balance("Ana Silva") == points.TOUR
    points.saw_tours("Ana Silva", points.TOURS)
    points.saw_tours("Ana Silva", points.TOURS)
    assert points.balance("Ana Silva") == 5 * points.TOUR + points.ALL_TOURS

def test_opening_and_joining_give_points_once_a_day(ana, monkeypatch):
    for _ in range(2):
        club_page.act("Ana Silva", GAME)
        club_page.act("Rui Sousa", {"do": "join", "id": last_game(), "seat": 1})
    assert points.balance("Ana Silva") == points.OPEN and points.balance("Rui Sousa") == points.JOIN
    monkeypatch.setattr(points, "today", lambda: "2030-01-01")
    club_page.act("Ana Silva", GAME)
    assert points.balance("Ana Silva") == 2 * points.OPEN

def test_cancelling_or_leaving_gives_the_points_back(ana):
    club_page.act("Ana Silva", GAME)
    club_page.act("Rui Sousa", {"do": "join", "id": last_game(), "seat": 1})
    club_page.act("Rui Sousa", {"do": "leave", "id": last_game(), "seat": 1})
    club_page.act("Ana Silva", {"do": "cancel", "id": last_game()})
    assert points.balance("Ana Silva") == 0 == points.balance("Rui Sousa")

def test_what_is_refused_gives_nothing(ana):
    club_page.act("Ana Silva", {**GAME, "place": ""})
    club_page.act("Ana Silva", GAME)
    club_page.act("Rui Sousa", {"do": "join", "id": last_game(), "seat": 0})  # it is taken
    assert points.balance("Ana Silva") == points.OPEN and points.balance("Rui Sousa") == 0

def test_only_who_writes_the_result_wins_points(ana, monkeypatch):
    four = ["Ana Silva", "Rui Sousa", "Eva Reis", "Tom Paz"]
    game = {"id": 1, "seats": four}
    monkeypatch.setattr(club_page, "played_games", lambda club, me: [game])
    monkeypatch.setattr(results_page, "save_club_game", lambda *args: [])
    club_page.act("Ana Silva", {"do": "result", "id": 1, "partner": "Rui Sousa", "score": "6-4 6-4"})
    assert [points.balance(player) for player in four] == [points.RESULT, 0, 0, 0]

def test_a_prize_uses_points_and_goes_on_the_card(ana):
    give("Ana Silva", 30)
    assert points.choose(ana, "grass") is None
    account = store.make_accounts().by_email("ana@mail.pt")
    assert account["look"] == "grass" and points.balance("Ana Silva") == 10
    assert points.choose(ana, "night") == "Almost there: 30 more points and Night game is yours."
    assert points.choose(ana, "invented") == "Choose a prize from the list."
    assert points.wear(ana, "night") == "Choose a card that is yours."
    assert points.wear(ana, points.FIRST_LOOK) is None and points.owned("Ana Silva") == ["grass"]

def test_an_offer_costs_more_than_the_cards_and_does_not_change_the_card(ana):
    assert min(cost for _, cost in points.OFFERS.values()) > max(cost for _, cost in points.CARDS.values())
    give("Ana Silva", 300)
    assert points.choose(ana, "game") is None
    assert points.balance("Ana Silva") == 0 and points.owned("Ana Silva") == ["game"]
    assert "look" not in store.make_accounts().by_email("ana@mail.pt")
    assert points.wear(ana, "game") == "Choose a card that is yours."

def test_the_page_says_that_the_offers_are_examples():
    script = (draw.WEB / "points.js").read_text(encoding="utf-8")
    assert "These offers are examples for now." in script and "<small>Example</small>" in script

def test_a_prize_is_only_paid_once(ana):
    give("Ana Silva", 200)
    points.choose(ana, "grass")
    assert points.choose(ana, "grass") == "Grass court is already yours."
    assert points.balance("Ana Silva") == 180

def test_two_tabs_cannot_use_the_same_points(ana, monkeypatch):
    give("Ana Silva", 100)
    real, first = points.balance, []

    def other_tab(player):
        now = real(player)
        if not first:  # the other tab chooses right after this one read the balance
            first.append(True)
            store.make_points().add({"player": player, "what": "prize night", "points": -90, "day": "x"})
        return now
    monkeypatch.setattr(points, "balance", other_tab)
    assert "another tab" in points.choose(ana, "grass")
    assert real("Ana Silva") == 10 and points.owned("Ana Silva") == ["night"]

def test_each_person_only_receives_their_own_points(ana):
    accounts.sign_up(RUI)
    give("Rui Sousa", 77)
    page = points.page_data(ana)
    assert page["balance"] == 0 and page["rows"] == []
    visitor_page = points.page_data(None)
    assert visitor_page["balance"] is None and visitor_page["rows"] == []

def test_the_points_follow_the_account_and_go_with_it(ana):
    give("Ana Silva", 30)
    account = accounts.play_as(ana, "P07")
    assert points.balance("P07") == 30 and points.balance("Ana Silva") == 0
    accounts.delete(account)
    assert "P07" not in (config.DATA_DIR / "points.json").read_text(encoding="utf-8")

def test_the_window_in_the_corner_says_what_changed(ana):
    before = points.rows("Ana Silva")
    assert points.news("Ana Silva", before) is None
    club_page.act("Ana Silva", GAME)
    assert points.news("Ana Silva", before) == {"change": points.OPEN, "why": "Opened a game", "balance": 20}
    before = points.rows("Ana Silva")
    club_page.act("Ana Silva", {"do": "cancel", "id": last_game()})
    assert points.news("Ana Silva", before) == {
        "change": -points.OPEN, "why": "The points of that game went back", "balance": 0}

class Sent(dict):
    """What the browser sends, as draw() returns it."""
    __getattr__ = dict.get

def test_the_tours_that_the_browser_sends_count_only_with_an_account(ana, monkeypatch):
    tab = open_tab(ana, monkeypatch)
    tab["club"] = Sent(toured="Club Coach")
    visitor.toured("club")
    assert points.balance("Ana Silva") == 20 and tab.won["change"] == 20
    tab.won = tab.account = None
    visitor.toured("club")
    assert tab.won is None

def test_each_account_has_its_own_tours_in_the_same_browser(ana, monkeypatch):
    tab = open_tab(ana, monkeypatch)
    tab["club"] = Sent(toured="Club Coach")
    visitor.toured("club")
    first = visitor.for_the_page()
    visitor.enter(accounts.sign_up(RUI))
    second = visitor.for_the_page()
    assert (first["toured"], second["toured"]) == (["Club", "Coach"], [])
    assert first["who"] != second["who"] and "ana" not in first["who"]
    tab.account = None
    assert (visitor.for_the_page()["who"], visitor.for_the_page()["toured"]) == (None, [])
