"""Tests the accounts: signing up, signing in, staying signed in and choosing a player."""
import datetime
from types import SimpleNamespace

import pytest

from padelbuddy import accounts, store
from web import visitor

ANA = {"name": "Ana Silva", "email": "Ana@mail.pt ", "password": "one long password", "agree": "yes"}
RUI = {"name": "Rui Sousa", "email": "rui@mail.pt", "password": "another password", "agree": "yes"}

pytestmark = pytest.mark.usefixtures("offline")

def sign_in(person, password=None):
    return accounts.sign_in({"email": person["email"], "password": password or person["password"]})

def test_signing_up_and_in_again():
    accounts.sign_up(ANA)
    assert sign_in(ANA)["player"] == "Ana Silva"
    assert store.make_club().people()[0]["player"] == "Ana Silva"  # she is in the club

def test_the_password_and_the_token_are_never_saved():
    accounts.sign_up(ANA)
    token = accounts.new_session("ana@mail.pt")
    saved = str(store.make_accounts().by_email("ana@mail.pt")) + str(
        store.make_accounts().session(accounts.token_hash(token)))
    assert ANA["password"] not in saved and token not in saved
    assert accounts.hashed("the same") != accounts.hashed("the same")  # each one has its own salt

@pytest.mark.parametrize("change, words", [
    ({"name": "An"}, "3 to 40"),
    ({"email": "ana"}, "email"),
    ({"email": {"$ne": None}}, "email"),  # a MongoDB search instead of a text
    ({"password": "short"}, "8 to 100"),
    ({"agree": None}, "accept the terms"),
])
def test_what_is_wrong_is_said_in_words(change, words):
    with pytest.raises(accounts.Problem, match=words):
        accounts.sign_up({**ANA, **change})

def test_no_two_accounts_with_the_same_email_or_name():
    accounts.sign_up(ANA)
    with pytest.raises(accounts.Problem, match="with this email"):
        accounts.sign_up({**RUI, "email": "ANA@mail.pt"})
    with pytest.raises(accounts.Problem, match="already a player"):
        accounts.sign_up({**RUI, "name": "ana silva"})

def test_who_signs_up_with_the_name_of_a_recorded_player_is_that_player():
    account = accounts.sign_up({**ANA, "name": "miguel cardoso"})
    assert (account["player"], account["name"]) == ("P80", "Miguel Cardoso")
    with pytest.raises(accounts.Problem, match="already a player"):  # only the first one
        accounts.sign_up({**RUI, "name": "Miguel Cardoso"})

def test_the_answer_does_not_say_if_the_email_has_an_account():
    accounts.sign_up(ANA)
    for person in (ANA, RUI):
        with pytest.raises(accounts.Problem, match="email or the password is wrong"):
            sign_in(person, "wrong password")

def test_after_five_wrong_passwords_the_account_waits(monkeypatch):
    accounts.sign_up(ANA)
    for _ in range(accounts.WRONG):
        with pytest.raises(accounts.Problem, match="is wrong"):
            sign_in(ANA, "wrong password")
    with pytest.raises(accounts.Problem, match="Too many"):
        sign_in(ANA)
    later = accounts.now() + accounts.WAIT
    monkeypatch.setattr(accounts, "now", lambda: later)
    assert sign_in(ANA)["name"] == "Ana Silva"
    assert store.make_accounts().by_email("ana@mail.pt")["wrong"] == 0

def test_the_browser_stays_signed_in_until_signing_out_or_30_days(monkeypatch):
    accounts.sign_up(ANA)
    token, other = accounts.new_session("ana@mail.pt"), accounts.new_session("ana@mail.pt")
    assert accounts.back(token)["name"] == "Ana Silva"
    accounts.sign_out(token)
    assert accounts.back(token) is None and accounts.back("invented") is None
    later = accounts.now() + accounts.STAYS + datetime.timedelta(minutes=1)
    monkeypatch.setattr(accounts, "now", lambda: later)
    assert accounts.back(other) is None

def test_each_player_belongs_to_one_account():
    ana, rui = accounts.sign_up(ANA), accounts.sign_up(RUI)
    assert accounts.play_as(ana, "P07")["player"] == "P07"
    assert accounts.free_players(["P07", "P08"]) == ["P08"]
    for player in ("P07", "Ana Silva", "Nobody"):
        with pytest.raises(accounts.Problem):
            accounts.play_as(rui, player)

def test_an_account_is_always_the_same_player():
    ana = accounts.sign_up(ANA)
    accounts.play_as(ana, "P07")
    for account in (sign_in(ANA), ana):  # `ana` is a tab left open since before the choice
        for player in ("P08", "P07", "Ana Silva"):
            with pytest.raises(accounts.Problem, match="already Marco Pires"):
                accounts.play_as(account, player)
    assert sign_in(ANA)["player"] == "P07"
    accounts.delete(ana)
    with pytest.raises(accounts.Problem, match="deleted"):
        accounts.play_as(ana, "P08")

def test_a_new_name_takes_everything_with_it():
    ana = accounts.sign_up(ANA)
    accounts.sign_up(RUI)
    store.make_goals().add_goal({"player": "Ana Silva", "goal": "Lobs"})
    store.make_friends().add("Ana Silva", "Rui Sousa")
    ana = accounts.change_name(ana, " Ana Costa ")
    for account in (ana, sign_in(ANA)):
        assert (account["player"], account["name"]) == ("Ana Costa", "Ana Costa")
    assert [goal["player"] for goal in store.make_goals().all_goals()] == ["Ana Costa"]
    assert store.make_friends().friends("Rui Sousa") == ["Ana Costa"]
    assert sorted(person["player"] for person in store.make_club().people()) == ["Ana Costa", "Rui Sousa"]
    assert accounts.change_name(ana, "Ána Costa")["player"] == "Ána Costa"  # only the accent
    accounts.sign_up({**ANA, "email": "other@mail.pt"})  # the first name is free again

@pytest.mark.parametrize("name, words", [
    ("An", "3 to 40"), ("rui sousa", "already a player"), ("Marco Pires", "recorded player")])
def test_a_new_name_that_cannot_be_used(name, words):
    ana = accounts.sign_up(ANA)
    accounts.sign_up(RUI)
    with pytest.raises(accounts.Problem, match=words):
        accounts.change_name(ana, name)
    assert sign_in(ANA)["player"] == "Ana Silva"

def test_a_recorded_player_keeps_the_name():
    ana = accounts.play_as(accounts.sign_up(ANA), "P07")
    with pytest.raises(accounts.Problem, match="cannot change"):
        accounts.change_name(ana, "Ana Costa")

def test_google_makes_the_account_once():
    accounts.sign_up(ANA)
    assert accounts.with_google("Eva@mail.pt", "Ana Silva")["name"] == "Ana Silva 2"
    assert accounts.with_google("eva@mail.pt", "Eva")["name"] == "Ana Silva 2"
    with pytest.raises(accounts.Problem, match="is wrong"):  # it has no password
        accounts.sign_in({"email": "eva@mail.pt", "password": "any password"})

def test_google_ends_a_password_that_somebody_else_may_have_chosen():
    accounts.sign_up(ANA)
    token = accounts.new_session("ana@mail.pt")
    assert accounts.with_google("ana@mail.pt", "Ana")["name"] == "Ana Silva"
    assert accounts.back(token) is None
    with pytest.raises(accounts.Problem):
        sign_in(ANA)

def club_of(ana):
    """Ana opens a game with a message in it, writes to everyone, and sits in a game of Rui's."""
    accounts.sign_up(RUI)
    club, seats = store.make_club(), [None, None, None]
    club.save_person(ana["player"], {"about": "Evenings"})
    hers = club.add("games", {"host": ana["player"], "seats": [ana["player"], *seats]})
    his = club.add("games", {"host": "Rui Sousa", "seats": ["Rui Sousa", ana["player"], None, None]})
    for room, player in ((hers["id"], "Rui Sousa"), (0, ana["player"]), (0, "Rui Sousa")):
        club.add("messages", {"room": room, "player": player, "text": "Hello"})
    return club, his

def test_what_is_in_the_club_goes_with_the_account_to_its_new_player():
    ana = accounts.sign_up(ANA)
    club, _ = club_of(ana)
    accounts.play_as(ana, "P07")
    assert "Ana Silva" not in str([club.people(), club.games(), club.messages(0, 9)])
    assert {"player": "P07", "about": "Evenings"} in club.people()
    assert [game["seats"][:2] for game in club.games()] == [["P07", None], ["Rui Sousa", "P07"]]
    with pytest.raises(accounts.Problem, match="already a player"):  # nobody else can take her old name
        accounts.sign_up({**RUI, "email": "other@mail.pt", "name": "Ana Silva"})

class State(dict):
    """Works like st.session_state, where the keys are also attributes."""
    __getattr__, __setattr__ = dict.get, dict.__setitem__

def open_tab(account, monkeypatch):
    """Opens a browser tab where this account is signed in, as the pages see it."""
    monkeypatch.setattr(visitor, "st", SimpleNamespace(session_state=State(), user={}))
    visitor.enter(account)
    return visitor.st.session_state

def test_a_tab_left_open_cannot_write_after_the_account_is_deleted(monkeypatch):
    ana = accounts.sign_up(ANA)
    tab = open_tab(ana, monkeypatch)
    assert visitor.account()["player"] == "Ana Silva"
    accounts.delete(ana)
    assert visitor.account() is None and tab.account is None and tab.me is None

def test_a_new_account_forgets_the_player_and_the_match_that_were_open(monkeypatch):
    state = State(players_name="P80", matches_match="G1", matches_player="P80")
    monkeypatch.setattr(visitor, "st", SimpleNamespace(session_state=state, user={}))
    visitor.enter(accounts.sign_up(ANA))
    assert state.me == "Ana Silva"
    assert state.players_name is state.matches_match is state.matches_player is None

def test_a_tab_left_open_follows_the_account(monkeypatch):
    ana = accounts.sign_up(ANA)
    tab = open_tab(ana, monkeypatch)
    accounts.play_as(ana, "P07")  # on another computer
    assert visitor.account()["player"] == "P07" == tab.me
    google = accounts.with_google("ana@mail.pt", "Ana")  # the owner of the email takes the account back
    assert visitor.account() is None
    open_tab(google, monkeypatch)
    assert visitor.account()["player"] == "P07"

def test_deleting_an_account_leaves_nothing_of_that_person_and_keeps_the_others():
    ana = accounts.sign_up(ANA)
    club, his = club_of(ana)
    for player in ("Ana Silva", "Rui Sousa"):
        store.make_goals().add_goal({"player": player, "goal": "Lobs", "date": "2026-12-01"})
    token = accounts.new_session("ana@mail.pt")
    accounts.delete(ana)
    assert accounts.back(token) is None and store.make_accounts().by_email("ana@mail.pt") is None
    goals = store.make_goals().all_goals()
    assert "Ana Silva" not in str([club.people(), club.games(), club.messages(0, 9), goals])
    assert [game["id"] for game in club.games()] == [his["id"]]
    assert [message["player"] for message in club.messages(0, 9)] == ["Rui Sousa"]
    assert club.messages(1, 9) == []  # the chat of her game went with it
    assert len(goals) == 1 and sign_in(RUI)
    assert accounts.sign_up(ANA)  # the email and the name are free again

def test_the_plans_and_the_conversations_follow_the_player_and_go_with_the_account():
    ana = accounts.sign_up(ANA)
    for player in ("Ana Silva", "Rui Sousa"):
        store.make_plans().add({"player": player, "plan": "Lob"})
        store.make_chats().save({"id": player, "player": player, "title": "Hello", "messages": []})
    ana = accounts.play_as(ana, "P07")
    assert len(store.make_plans().all("P07")) == len(store.make_chats().titles("P07")) == 1
    accounts.delete(ana)  # also for a recorded player, because nobody else can see them
    assert store.make_plans().all("P07") == store.make_chats().titles("P07") == []
    assert len(store.make_plans().all("Rui Sousa")) == len(store.make_chats().titles("Rui Sousa")) == 1

def test_the_goals_of_a_recorded_player_stay():
    ana = accounts.sign_up({**ANA, "name": "Marco Pires"})
    store.make_goals().add_goal({"player": "P07", "goal": "Lobs", "date": "2026-12-01"})
    accounts.delete(ana)
    assert len(store.make_goals().all_goals()) == 1

def test_who_has_the_name_of_a_player_inside_a_longer_one_is_asked_once():
    account = accounts.with_google("afonso@mail.pt", "Afonso Maria LINCE Fernandes")
    assert account["player"] == "Afonso Maria LINCE Fernandes"  # nobody becomes a player without saying yes
    assert accounts.looks_like(account) == "P52"
    assert accounts.looks_like(accounts.not_them(account)) is None
    assert accounts.looks_like(accounts.with_google("afonso@mail.pt", "Afonso")) is None  # the next time

def test_who_is_not_asked():
    accounts.sign_up({**RUI, "name": "Afonso Lince"})  # now P52 has an account
    for number, name in enumerate(["Afonso Lince Fernandes", "Afonso Fernandes", "Rui", "Marco Pires"]):
        account = accounts.with_google(f"{number}@mail.pt", name)
        assert accounts.looks_like(account) is None, name

def test_what_was_saved_in_the_persons_own_name_goes_with_them():
    account = accounts.with_google("afonso@mail.pt", "Afonso Lince Fernandes")
    goals, results = store.make_goals(), store.make_results()
    for player in ("Afonso Lince Fernandes", "P07"):
        goals.add_goal({"player": player, "goal": "Fewer errors at the net", "date": "2026-12-29"})
        results.add_result({"player": player, "score": "6-1 6-1"})
    accounts.play_as(account, "P52")
    assert [goal["player"] for goal in goals.all_goals()] == ["P52", "P07"]
    assert [row["player"] for row in results.all_results()] == ["P52", "P07"]

def test_the_version_and_the_date_of_the_terms_are_saved():
    accounts.sign_up(ANA)
    accounts.with_google("eva@mail.pt", "Eva Reis")
    for email in ("ana@mail.pt", "eva@mail.pt"):
        saved = store.make_accounts().by_email(email)
        assert saved["terms"] == accounts.TERMS
        assert accounts.now() - saved["terms_at"] < datetime.timedelta(minutes=1)

def from_before_the_terms():
    """Returns Ana's account as it would be if she signed up before the terms existed."""
    accounts.sign_up(ANA)
    store.make_accounts().change("ana@mail.pt", {"terms": None})
    return sign_in(ANA)

def test_an_account_from_before_the_terms_only_enters_after_accepting(monkeypatch):
    tab = open_tab(from_before_the_terms(), monkeypatch)
    assert tab.account is None and visitor.account() is None  # so no page lets her write
    visitor.agree()
    assert tab.account["player"] == "Ana Silva" == tab.me and tab.waiting is None
    assert accounts.has_agreed(sign_in(ANA))  # the next time she is not asked

def test_a_new_version_of_the_terms_asks_everybody_again(monkeypatch):
    accounts.sign_up(ANA)
    monkeypatch.setattr(accounts, "TERMS", "1 January 2030")
    assert not accounts.has_agreed(sign_in(ANA))

def test_who_does_not_accept_is_signed_out_and_keeps_the_account(monkeypatch):
    account = from_before_the_terms()
    token = accounts.new_session("ana@mail.pt")
    monkeypatch.setattr(visitor, "st", SimpleNamespace(session_state=State(), user={}))
    visitor.enter(account, token)
    visitor.leave()
    tab = visitor.st.session_state
    assert tab.waiting is None and tab.account is None and tab.token == ""
    assert accounts.back(token) is None and sign_in(ANA)

def test_accepting_after_the_account_was_deleted_leaves(monkeypatch):
    account = from_before_the_terms()
    tab = open_tab(account, monkeypatch)
    accounts.delete(account)
    visitor.agree()
    assert tab.account is None and tab.waiting is None and not accounts.exists("ana@mail.pt")

class GoogleUser(dict):
    """Works like st.user after Google's page."""
    __getattr__ = dict.get

def test_someone_new_from_google_has_no_account_until_accepting(monkeypatch):
    user = GoogleUser(is_logged_in=True, email_verified=True, email="Eva@mail.pt", name="Eva Reis")
    monkeypatch.setattr(visitor, "st", SimpleNamespace(session_state=State(), user=user))
    visitor.arrive()
    visitor.arrive()  # the app runs again while the page waits for the answer
    tab = visitor.st.session_state
    assert tab.account is None and not accounts.exists("Eva@mail.pt")
    visitor.agree()
    assert tab.account["player"] == "Eva Reis" and tab.account["new"]
    assert accounts.exists("Eva@mail.pt")
