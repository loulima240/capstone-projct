"""The app starts and every page renders, without a key and without network."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from houseassistant import config, texts

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["home", "tasks", "expenses", "shopping", "calendar", "assistant", "worker", "profile"]


def test_model_is_one_fixed_id():
    assert config.MODEL.startswith("claude-")


def test_every_page_has_a_title_in_texts():
    assert set(PAGES) == set(texts.NAV)


def test_app_starts_on_home():
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not app.exception
    assert app.title[0].value == config.APP_NAME


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py")).run()
    assert not app.exception
    assert app.title[0].value == (config.APP_NAME if page == "home" else texts.NAV[page])


@pytest.mark.parametrize("page", ["assistant", "worker"])
def test_pages_with_the_agent_show_the_ai_notice(page):
    app = AppTest.from_file(str(ROOT / "pages" / f"{page}.py")).run()
    assert app.caption[0].value == texts.AI_NOTICE
