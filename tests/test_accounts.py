"""The accounts: signing up and in, staying signed in, and one player for each account."""
import datetime
import re
from types import SimpleNamespace

import pytest

from padelbuddy import accounts, config, mail, store
from web import visitor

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
    ana = accounts.play_as(ana, "P07")
    accounts.play_as(ana, "P07")  # the same again changes nothing
    assert "Ana Silva" not in str([club.people(), club.games(), club.messages(0, 9)])
    assert {"player": "P07", "about": "Evenings"} in club.people()
    assert [game["seats"][:2] for game in club.games()] == [["P07", None], ["Rui Sousa", "P07"]]
    with pytest.raises(accounts.Problem, match="already a player"):  # her own name stays hers
        accounts.sign_up({**RUI, "email": "other@mail.pt", "name": "Ana Silva"})


class State(dict):
    """st.session_state: its keys are attributes too."""
    __getattr__, __setattr__ = dict.get, dict.__setitem__


def open_tab(account, monkeypatch):
    """A tab of the browser where this account signed in, as the pages see it."""
    monkeypatch.setattr(visitor, "st", SimpleNamespace(session_state=State(), user={}))
    visitor.enter(account)
    return visitor.st.session_state


def test_a_tab_left_open_cannot_write_after_the_account_is_deleted(monkeypatch):
    ana = accounts.sign_up(ANA)
    tab = open_tab(ana, monkeypatch)
    assert visitor.account()["player"] == "Ana Silva"
    accounts.delete(ana)
    assert visitor.account() is None and tab.account is None and tab.me is None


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
        store.make_store().add_goal({"player": player, "goal": "Lobs", "date": "2026-12-01"})
    token = accounts.new_session("ana@mail.pt")
    accounts.delete(ana)
    assert accounts.back(token) is None and store.make_accounts().by_email("ana@mail.pt") is None
    goals = store.make_store().all_goals()
    assert "Ana Silva" not in str([club.people(), club.games(), club.messages(0, 9), goals])
    assert [game["id"] for game in club.games()] == [his["id"]]
    assert [message["player"] for message in club.messages(0, 9)] == ["Rui Sousa"]
    assert club.messages(1, 9) == []  # the chat of her game went with it
    assert len(goals) == 1 and sign_in(RUI)
    assert accounts.sign_up(ANA)  # the email and the name are free again


def test_the_goals_of_a_recorded_player_stay():
    ana = accounts.sign_up({**ANA, "name": "Marco Pires"})
    store.make_store().add_goal({"player": "P07", "goal": "Lobs", "date": "2026-12-01"})
    accounts.delete(ana)
    assert len(store.make_store().all_goals()) == 1


# a new password

NEW = "four words in a row"


@pytest.fixture
def inbox(monkeypatch):
    """The emails that the app would send: (to, code)."""
    sent = []
    monkeypatch.setattr(mail, "send", lambda to, subject, text: sent.append(
        (to, re.search(r"[A-Z2-9]{4}-[A-Z2-9]{4}", text).group())))
    return sent


def use(code, email="ana@mail.pt", password=NEW):
    return accounts.use_code({"email": email, "code": code, "password": password})


def later(monkeypatch, wait):
    at = accounts.now() + wait
    monkeypatch.setattr(accounts, "now", lambda: at)


@pytest.mark.parametrize("password", ["password123", "11111111", "Ana Silva", "anasilva", "ana@mail.pt"])
def test_a_password_that_is_easy_to_guess_is_refused(password):
    with pytest.raises(accounts.Problem, match="too easy"):
        accounts.sign_up({**ANA, "password": password})
    assert store.make_accounts().by_email("ana@mail.pt") is None


def test_changing_the_password_needs_the_old_one_and_signs_out_the_others():
    ana = accounts.sign_up(ANA)
    token = accounts.new_session("ana@mail.pt")
    with pytest.raises(accounts.Problem, match="not that one"):
        accounts.change_password(ana, {"old": "not the password", "password": NEW})
    with pytest.raises(accounts.Problem, match="too easy"):
        accounts.change_password(ana, {"old": ANA["password"], "password": "12345678"})
    assert accounts.back(token)  # nothing changed until here
    accounts.change_password(ana, {"old": ANA["password"], "password": NEW})
    assert accounts.back(token) is None and sign_in(ANA, NEW)
    with pytest.raises(accounts.Problem):
        sign_in(ANA)


def test_who_came_with_google_can_choose_a_password_and_keeps_it():
    eva = accounts.with_google("eva@mail.pt", "Eva Reis")
    accounts.change_password(eva, {"password": NEW})
    accounts.with_google("eva@mail.pt", "Eva Reis")  # the email was already hers
    assert accounts.sign_in({"email": "eva@mail.pt", "password": NEW})["name"] == "Eva Reis"


def test_a_code_gives_a_new_password_once(inbox):
    accounts.sign_up(ANA)
    token = accounts.new_session("ana@mail.pt")
    accounts.send_code({"email": " ANA@mail.pt"})
    ((to, code),) = inbox
    assert to == "ana@mail.pt" and code not in str(store.make_accounts().by_email(to))
    with pytest.raises(accounts.Problem, match="too easy"):  # the code can still be used
        use(code, password="12345678")
    assert use(code.lower().replace("-", " "))["name"] == "Ana Silva"
    assert accounts.back(token) is None and sign_in(ANA, NEW)
    with pytest.raises(accounts.Problem, match="wrong or too old"):
        use(code)
    accounts.with_google("ana@mail.pt", "Ana")  # the code showed that the email is hers
    assert sign_in(ANA, NEW)


def test_an_email_without_an_account_gets_the_same_answer_and_no_email(inbox):
    accounts.sign_up(ANA)
    assert accounts.send_code({"email": "ana@mail.pt"}) == accounts.send_code({"email": "rui@mail.pt"})
    assert [to for to, _ in inbox] == ["ana@mail.pt"]
    for email in ("ana@mail.pt", "rui@mail.pt"):
        with pytest.raises(accounts.Problem, match="wrong or too old"):
            use("AAAA-AAAA", email)


def test_a_code_ends_after_five_wrong_tries_or_15_minutes(inbox, monkeypatch):
    accounts.sign_up(ANA)
    accounts.send_code({"email": "ana@mail.pt"})
    accounts.send_code({"email": "ana@mail.pt"})  # too soon: only one email
    assert len(inbox) == 1
    for _ in range(accounts.WRONG):
        with pytest.raises(accounts.Problem):
            use("AAAA-AAAA")
    with pytest.raises(accounts.Problem):
        use(inbox[0][1])
    later(monkeypatch, accounts.WAIT)
    accounts.send_code({"email": "ana@mail.pt"})
    later(monkeypatch, accounts.CODE_LASTS)
    with pytest.raises(accounts.Problem):
        use(inbox[1][1])
    assert sign_in(ANA)  # and the password is still the same


def test_after_too_many_wrong_passwords_a_code_opens_the_account(inbox):
    accounts.sign_up(ANA)
    for _ in range(accounts.WRONG):
        with pytest.raises(accounts.Problem):
            sign_in(ANA, "wrong password")
    accounts.send_code({"email": "ana@mail.pt"})
    use(inbox[0][1])
    assert sign_in(ANA, NEW)


def test_when_the_email_does_not_leave_the_person_can_ask_again(inbox, monkeypatch):
    accounts.sign_up(ANA)
    works = mail.send

    def fails(*email):
        raise TimeoutError
    monkeypatch.setattr(mail, "send", fails)
    with pytest.raises(accounts.Problem, match="could not be sent"):
        accounts.send_code({"email": "ana@mail.pt"})
    monkeypatch.setattr(mail, "send", works)
    accounts.send_code({"email": "ana@mail.pt"})
    assert len(inbox) == 1


def test_two_addresses_in_one_are_refused():
    with pytest.raises(accounts.Problem, match="email address"):
        accounts.sign_up({**ANA, "email": "ana,rui@mail.pt"})


def test_the_email_goes_to_gmail_with_the_password_of_the_app(monkeypatch):
    calls = []

    class Server:
        def __init__(self, *address, **settings):
            calls.append((address, settings["context"].check_hostname))

        def __enter__(self):
            return self

        def __exit__(self, *error):
            pass

        def login(self, *who):
            calls.append(who)

        def send_message(self, message):
            calls.append((message["To"], message["From"], message.get_content().strip()))
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Server)
    monkeypatch.setattr(config, "EMAIL_ADDRESS", "team@gmail.com")
    monkeypatch.setattr(config, "EMAIL_PASSWORD", "secret")
    assert mail.ready()
    mail.send("ana@mail.pt", "Your code", "Olá")
    assert calls == [(("smtp.gmail.com", 465), True), ("team@gmail.com", "secret"),
                     ("ana@mail.pt", "PadelBuddy <team@gmail.com>", "Olá")]
