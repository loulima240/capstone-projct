"""The Results page with a photo already read: no key, no network, no games data."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from padelbuddy import config, store, tools
from padelbuddy.schemas import Match, ResultsPhoto, SetScore

PAGE = str(Path(__file__).resolve().parent.parent / "pages" / "results.py")
PHOTO = ResultsPhoto(kind="tournament", event="Club Cup", matches=[
    Match(team_1=["Ana", "Rui"], team_2=["Eva", "Tom"], winner="team_2", round="semi-final",
          sets=[SetScore(team_1=3, team_2=6), SetScore(team_1=4, team_2=6)]),
    Match(team_1=["Rita", "Joel"], team_2=["Ana", "Rui"], winner="not shown", round="group",
          sets=[SetScore(team_1=2, team_2=6), SetScore(team_1=6, team_2=5)]),  # 6-5 is not a finished set
    Match(team_1=["Eva", "Tom"], team_2=["Rita", "Joel"], winner="team_1", round="final",
          sets=[SetScore(team_1=6, team_2=1), SetScore(team_1=6, team_2=2)]),
])


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "API_KEY", "test")
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(tools, "run_tool", lambda name, arguments, confirm: {"players": [{"player": "P07"}]})


def test_only_my_good_matches_are_saved():
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state["photo"] = PHOTO
    app.run()
    app.selectbox[0].select("Ana").run()
    app.selectbox[1].select("P07").run()
    assert not app.exception
    # the group match, from Ana's side 6-2 5-6, cannot be saved
    assert any("5-6) is not a finished padel set" in w.value for w in app.warning)
    assert app.button[-1].label == "Save 1 result(s)"
    app.button[-1].click().run()  # Save
    saved = store.make_results().all_results()
    assert len(saved) == 1  # the final is not Ana's, and the group match has a problem
    assert saved[0]["score"] == "3-6 4-6" and saved[0]["won"] is False
    assert saved[0]["partner"] == "Rui" and saved[0]["opponents"] == "Eva, Tom"


def test_a_new_player_is_saved_by_name_and_found_next_time():
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state["photo"] = PHOTO
    app.run()
    app.selectbox[0].select("Ana").run()
    app.selectbox[1].select("New player: I have no recorded games").run()
    assert app.text_input[0].value == "Ana"  # the name from the photo, which the user can change
    app.button[-1].click().run()  # Save
    assert store.make_results().all_results()[0]["player"] == "Ana"
    assert tools.list_results(tools.ListResults(player="Ana"))["lost"] == 1

    app = AppTest.from_file(PAGE, default_timeout=30)  # the next photo: Ana is in the list now
    app.session_state["photo"] = PHOTO
    app.run()
    assert "Ana" in app.selectbox[1].options



def test_the_saved_results_are_shown_without_a_photo():
    store.make_results().add_result({"player": "Ana", "name": "Ana", "date": "2026-12-01",
                                     "event": "Club Cup", "round": "", "partner": "Rui",
                                     "opponents": "Eva, Tom", "score": "3-6 4-6", "won": False})
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.run()  # no photo read yet
    app.selectbox[0].select("Ana").run()
    assert not app.exception
    assert "0 won, 1 lost" in app.caption[-1].value


def test_a_delete_question_is_dropped_when_another_player_is_picked():
    for player in ("Bia", "Carl"):
        store.make_results().add_result({"player": player, "name": player, "date": "2026-12-01",
                                         "partner": "X", "opponents": "Y, Z", "score": "6-1 6-1",
                                         "won": True})
    app = AppTest.from_file(PAGE, default_timeout=30)
    app.session_state["results_delete"] = {"player": "Bia", "ids": [1]}  # asked for Bia...
    app.run()
    app.selectbox[0].select("Carl").run()  # ...then the user picked Carl
    assert not any("Delete" in w.value for w in app.warning)
    assert len(store.make_results().all_results()) == 2
