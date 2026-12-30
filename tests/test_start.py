"""Tests the first steps of a new account, which only appear once."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from test_accounts import ANA, RUI, offline, sign_in  # noqa: F401  offline: files in a folder of the test

from padelbuddy import accounts, club_page, config, friends, warm_up
from web import draw

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def no_games(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(warm_up, "start", lambda: None)


def opened(account):
    """Checks if the app opens on the first steps. Home shows an error here because there are no games,
    and the first steps don't."""
    app = AppTest.from_file(APP, default_timeout=30)
    app.session_state["welcomed"] = True
    app.session_state["account"] = account
    app.session_state["me"] = account["player"]
    app.run()
    assert not app.exception
    return not app.error


def test_a_new_account_sees_the_first_steps():
    assert opened(accounts.sign_up(ANA))


def test_who_signs_in_again_does_not():
    accounts.sign_up(ANA)
    assert not opened(sign_in(ANA))


def test_the_first_account_with_google_is_new_and_the_next_time_it_is_not():
    assert accounts.with_google("ana@mail.pt", "Ana Silva")["new"]
    assert "new" not in accounts.with_google("ana@mail.pt", "Ana Silva")


def test_who_may_be_a_recorded_player_is_asked_that_first():
    assert not opened(accounts.sign_up({**ANA, "name": "Miguel Santos Cardoso"}))


@pytest.fixture
def drawn(monkeypatch):
    """Keeps the data that each page sends to its JavaScript."""
    data_of, draw_page = {}, draw.draw

    def keep(name, data, key):
        data_of[name] = data
        return draw_page(name, data, key)

    monkeypatch.setattr(draw, "draw", keep)
    return data_of


def test_the_steps_open_with_what_the_person_already_chose_in_the_club(drawn):
    account = accounts.sign_up(ANA)
    assert opened(account)
    assert "free" not in drawn["start"]["saved"]  # nothing chosen yet
    club_page.act("Ana Silva", {"do": "card", "side": "left", "mood": "training", "about": "",
                                "free": ["Thu evening"]})
    assert opened(account)
    assert drawn["start"]["saved"]["side"] == "left" and drawn["start"]["saved"]["free"] == ["Thu evening"]


def test_only_a_new_account_goes_from_a_friends_link_to_the_steps(drawn):
    accounts.sign_up(RUI)
    for account, new in [(accounts.sign_up(ANA), True), (sign_in(ANA), False)]:
        page = AppTest.from_file(str(Path(APP).parent / "pages" / "friend.py"), default_timeout=30)
        page.query_params["code"] = friends.link_code("Rui Sousa")
        page.session_state["account"], page.session_state["friend_yes"] = account, True
        page.run()
        assert not page.exception
        assert drawn["friend"]["state"] == "friends" and drawn["friend"]["new"] == new


def test_who_has_to_accept_the_terms_sees_that_page_first(drawn):
    account = accounts.sign_up(ANA)
    app = AppTest.from_file(APP, default_timeout=30)
    app.session_state["waiting"] = {**account, "terms": None}
    app.run()
    assert not app.exception
    assert drawn["agree"]["known"] and "home" not in drawn and "welcome" not in drawn
