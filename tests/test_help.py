"""Tests that the questions of the help (web/help_questions.js) and the tours (web/tours.js) match the
menu and what each page draws."""
import json
import re

import pytest

from web import draw

TEXT = (draw.WEB / "help_questions.js").read_text(encoding="utf-8")
HELP = json.loads(TEXT[TEXT.index("{"):TEXT.rindex("}") + 1])
TOURS_TEXT = (draw.WEB / "tours.js").read_text(encoding="utf-8")
TOURS = json.loads(TOURS_TEXT[TOURS_TEXT.index("{"):TOURS_TEXT.rindex("}") + 1])
COMMON = (draw.WEB / "common.js").read_text(encoding="utf-8")
PAGES = re.findall(r'"(\w+)"', re.search(r"const PAGES = \[(.*?)\]", COMMON).group(1))


def test_every_page_of_the_menu_has_help():
    assert set(PAGES) <= set(HELP)


@pytest.mark.parametrize("page", HELP)
def test_the_questions_of_a_page(page):
    assert 3 <= len(HELP[page]) <= 5
    script = (draw.WEB / f"{page.lower()}.js").read_text(encoding="utf-8") + COMMON
    for question in HELP[page]:
        assert question["ask"].endswith("?")
        assert len(question["answer"]) <= 180  # it has to be short to fit on a phone
        for name in re.findall(r"[.#]([\w-]+)", question["at"]):  # this part still exists in the page
            assert re.search(rf"\b{name}\b", script), f"{page}: {name} is not in the page any more"


def test_the_menu_at_the_top_has_every_page():
    menu = COMMON[COMMON.index("const GROUPS"):COMMON.index("const ALL")]
    menu += COMMON[COMMON.index("const menu ="):COMMON.index("const footer")]
    for page in PAGES:
        assert re.search(rf'{page}: "|\["{page}"\]|data-page="{page}"', menu), f"{page} is not at the top"


@pytest.mark.parametrize("page", TOURS)
def test_the_tour_of_a_page(page):
    assert page in PAGES
    script = (draw.WEB / f"{page.lower()}.js").read_text(encoding="utf-8") + COMMON
    for step in TOURS[page]["steps"]:
        assert len(step["answer"]) <= 180
    parts = [step["at"] for step in TOURS[page]["steps"]] + [TOURS[page]["press"]]
    for name in re.findall(r"[.#]([\w-]+)", " ".join(parts)):
        assert re.search(rf"\b{name}\b", script), f"{page}: {name} is not in the page any more"


def test_the_first_steps_open_pages_that_have_a_tour():
    script = (draw.WEB / "start.js").read_text(encoding="utf-8")
    opens = re.findall(r'\["(\w+)", "', script[script.index("const OPENS"):script.index("const smallWeek")])
    assert opens and {page.capitalize() for page in opens} <= set(TOURS)
    python = (draw.WEB.parent / "pages" / "start.py").read_text(encoding="utf-8")
    assert all(f"'{page}'" in python for page in opens)
