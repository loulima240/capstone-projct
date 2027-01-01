"""Tests that the app starts and every page opens, without a key or network."""
from pathlib import Path

import pytest
import streamlit as st
from pymongo.errors import ServerSelectionTimeoutError
from streamlit import get_option
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features, warm_up
from web import visitor

ROOT = Path(__file__).resolve().parent.parent
PAGES = {
    "players": "Players",
    "matches": "Matches",
    "club": "Club",
    "coach": "Coach",
    "profile": "Profile",
}

@pytest.fixture(autouse=True)
def no_data(tmp_path, monkeypatch):
    # The pages must open even without the games, and a test should never read the real database.
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "GAMES_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(warm_up, "start", lambda: None)
    data.load.cache_clear()
    features.tables.cache_clear()

def test_model_is_one_fixed_id():
    assert config.MODEL.startswith("claude-")

def test_who_arrives_without_an_account_sees_the_welcome_page_once():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error  # it reads no games
    assert app.session_state["welcomed"]

def test_then_the_app_opens_on_home():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    app.session_state["welcomed"] = True
    app.run()
    assert not app.exception
    assert "could not be read" in app.error[0].value  # there are no games here, but the page still opens

def test_the_address_home_exists_besides_the_main_one(monkeypatch):
    addresses, navigation = [], st.navigation

    def keep(pages):
        addresses.extend(page.url_path for page in pages)
        return navigation(pages)

    monkeypatch.setattr(st, "navigation", keep)
    assert not AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run().exception
    assert "" in addresses and "home" in addresses  # without "home", Streamlit says "Page not found"

@pytest.mark.parametrize("page, title", PAGES.items())
def test_page_renders(page, title):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == title

def test_about_opens_without_the_games():
    app = AppTest.from_file(str(ROOT / "pages" / "about.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error

def test_the_page_of_an_old_link_opens_without_the_games():
    app = AppTest.from_file(str(ROOT / "pages" / "friend.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error

@pytest.mark.parametrize("page", ["privacy", "terms"])
def test_privacy_and_terms_open_without_the_games(page):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error

def test_when_the_database_fails_the_user_reads_a_plain_sentence(monkeypatch):
    def fail():
        raise ServerSelectionTimeoutError("cluster0.example.net: timed out")
    monkeypatch.setattr(visitor, "arrive", fail)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert any("We cannot reach the data right now." in html.proto.body for html in app.get("html"))

def test_the_menu_of_streamlit_is_hidden_before_any_page_opens(monkeypatch):
    # Here no page runs, so what hides the menu has to come from app.py.
    def fail():
        raise ServerSelectionTimeoutError("no database")
    monkeypatch.setattr(visitor, "arrive", fail)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert any("stSidebar" in html.proto.body for html in app.get("html"))

def test_the_technical_details_of_an_error_are_not_shown():
    assert get_option("client.showErrorDetails") == "none"

def test_the_coach_page_shows_the_ai_notice():
    app = AppTest.from_file(str(ROOT / "pages" / "coach.py"), default_timeout=30).run()
    assert app.caption[0].value.startswith("You are talking to an AI assistant.")
