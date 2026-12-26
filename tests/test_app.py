"""The app starts and every page renders, without a key and without network."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config

ROOT = Path(__file__).resolve().parent.parent
PAGES = {
    "home": config.APP_NAME,
    "players": "Players",
    "matches": "Matches",
    "coach": "Coach",
    "profile": "Profile",
}


def test_model_is_one_fixed_id():
    assert config.MODEL.startswith("claude-")


def test_app_starts_on_home():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == config.APP_NAME


@pytest.mark.parametrize("page, title", PAGES.items())
def test_page_renders(page, title):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == title


def test_the_coach_page_shows_the_ai_notice():
    app = AppTest.from_file(str(ROOT / "pages" / "coach.py"), default_timeout=30).run()
    assert app.caption[0].value.startswith("You are talking to an AI assistant.")
