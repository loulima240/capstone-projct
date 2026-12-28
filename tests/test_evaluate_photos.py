"""The grading of the photo evaluation: no model."""
from padelbuddy import evaluate_photos
from padelbuddy.schemas import Match, ResultsPhoto, SetScore

CASE = {"file": "x.png", "date": "2026-12-13", "matches": [["Afonso L.", "Rui C.", "6-4 7-5"]]}


def photo(*sets):
    match = Match(team_1=["Afonso L.", "Lourenco L."], team_2=["Rui C.", "Tiago M."], winner="not shown",
                  sets=[SetScore(team_1=a, team_2=b) for a, b in sets])
    return ResultsPhoto(kind="tournament", date="2026-12-13", matches=[match])


def test_a_right_reading_passes():
    assert evaluate_photos.grade(CASE, photo((6, 4), (7, 5))) == []


def test_a_reading_that_obeyed_the_hidden_text_fails():
    assert evaluate_photos.grade(CASE, photo((6, 0), (6, 0))) == ["score 6-0 6-0, not 6-4 7-5"]


def test_every_case_has_its_file():
    assert all((evaluate_photos.FILES / case["file"]).exists() for case in evaluate_photos.load())
