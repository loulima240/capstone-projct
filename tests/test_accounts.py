"""The accounts: signing up and in, staying signed in, and one player for each account."""
import datetime

import pytest

from padelbuddy import accounts, config, store

ANA = {"name": "Ana Silva", "email": "Ana@mail.pt ", "password": "one long password"}
RUI = {"name": "Rui Sousa", "email": "rui@mail.pt", "password": "another password"}


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)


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
    ({"email": {"$ne": None}}, "email"),  # not a text: a search of MongoDB
    ({"password": "short"}, "8 to 100"),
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
    accounts.play_as(sign_in(ANA), "Ana Silva")  # back to her own name
    assert accounts.play_as(rui, "P07")["player"] == "P07"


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
