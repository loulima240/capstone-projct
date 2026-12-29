"""Tests the rules of padel in check(), without the model or network."""
import datetime

import pytest

from padelbuddy import schemas
from padelbuddy.schemas import Match, ResultsPhoto, SetScore


def match(*sets, winner="not shown", team_1=("Ana", "Rui"), team_2=("Eva", "Tom")):
    return Match(team_1=list(team_1), team_2=list(team_2), winner=winner,
                 sets=[SetScore(team_1=a, team_2=b) for a, b in sets])


@pytest.mark.parametrize("a, b, won", [(6, 3, "team_1"), (4, 6, "team_2"), (7, 5, "team_1"), (6, 7, "team_2"),
                                       (10, 8, "team_1"), (6, 5, None), (8, 6, None), (5, 3, None),
                                       (12, 10, "team_1"), (10, 9, None), (50, 3, None), (12, 3, None)])
def test_which_scores_finish_a_set(a, b, won):
    assert schemas.set_winner(SetScore(team_1=a, team_2=b)) == won


def test_a_good_match_has_no_problems():
    assert schemas.check(match((6, 3), (4, 6), (10, 7), winner="team_1")) == []


def test_a_set_that_is_not_finished_is_a_problem():
    assert "set 2 (6-5) is not a finished padel set" in schemas.check(match((6, 3), (6, 5)))


def test_the_marked_winner_must_agree_with_the_score():
    problems = schemas.check(match((6, 3), (6, 2), winner="team_2"))
    assert problems == ["the document marks team_2 as winner, but the score says team_1"]


def test_each_pair_has_two_players():
    assert "team_2 does not have two players" in schemas.check(match((6, 3), (6, 2), team_2=("Eva",)))


@pytest.mark.parametrize("team_2", [("Eva", "Eva"), ("Eva", "ana ")])  # in one pair, or in both
def test_the_same_name_twice_is_a_problem(team_2):
    assert "the same name appears twice" in schemas.check(match((6, 3), (6, 2), team_2=team_2))[0]


def test_nobody_won_two_sets():
    assert schemas.check(match((6, 3), (3, 6))) == ["nobody won two sets"]


def test_a_third_set_played_at_two_nil_still_has_a_winner():  # some leagues play all three sets
    assert schemas.check(match((2, 6), (1, 6), (2, 6))) == []
    assert schemas.match_winner(match((2, 6), (1, 6), (2, 6))) == "team_2"


def test_a_date_in_the_future_is_a_problem():
    photo = ResultsPhoto(kind="one match", date=datetime.date(2027, 6, 1), matches=[match((6, 3), (6, 2))])
    assert schemas.check_photo(photo, datetime.date(2026, 12, 26)) == ["date 2027-06-01 is in the future"]
