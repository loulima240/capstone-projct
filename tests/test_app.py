"""The app starts and every page renders, without a key and without network."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, data, features, warm_up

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
    # The pages must open even without the games, and a test never reads the real database.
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
    assert "could not be read" in app.error[0].value  # no games here: the page still opens


@pytest.mark.parametrize("page, title", PAGES.items())
def test_page_renders(page, title):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == title


def test_about_opens_without_the_games():
    app = AppTest.from_file(str(ROOT / "pages" / "about.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error


def test_the_coach_page_shows_the_ai_notice():
    app = AppTest.from_file(str(ROOT / "pages" / "coach.py"), default_timeout=30).run()
    assert app.caption[0].value.startswith("You are talking to an AI assistant.")
