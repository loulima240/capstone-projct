"""Tests that the questions of the help (web/help_questions.js) match the menu and what each page
draws."""
import json
import re

import pytest

from web import draw

TEXT = (draw.WEB / "help_questions.js").read_text(encoding="utf-8")
HELP = json.loads(TEXT[TEXT.index("{"):TEXT.rindex("}") + 1])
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
