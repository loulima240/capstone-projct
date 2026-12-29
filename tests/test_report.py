"""Tests the player's report in PDF, both the text and that the file is created, without real data or
network."""
import pytest

from padelbuddy import player_page, player_summary, report

PAGE = {
    "name": "P52", "side": "left", "ball_kmh": None, "metres_per_minute": 38.4, "rank": None,
    "overall": {"games": 2, "won_games": 1, "won_points_pct": 51.2},
    "months": [{"month": "2026-03", "points_won_pct": 50.0}, {"month": "2026-09", "points_won_pct": 52.0}],
    "shots": [], "strong": None, "weak": None, "change": None, "best_partner": None, "min_games": 5,
    "court": {"all": {"squares": [0] * 400, "zones": [0] * 9}},
    "last_games": [{"match": "G2", "date": "2026-09-01", "won": True, "score": "4-6 6-3 7-5",
                    "partners": ["P1"], "opponents": ["P3", "P05"]}],
}


def shot(kind, ratio, shots=1000):
    return {"shot_type": kind, "shots": shots, "error_pct": 12.0, "all_players_error_pct": 10.0,
            "error_vs_average": ratio}


@pytest.fixture
def page(monkeypatch):
    """The page of a player, which each test can change before making the report."""
    page = dict(PAGE)
    monkeypatch.setattr(player_page, "page_data", lambda player: page)
    report.make.cache_clear()
    yield page
    report.make.cache_clear()


def test_it_says_what_it_is_based_on():
    page = {**PAGE, "shots": [shot("smash", 1.2), shot("serve", 0.5, shots=500)]}
    assert report.about(page) == ("Plays mostly on the left. Based on 2 matches and 1,500 shots, "
                                  "from March 2026 to September 2026.")


def test_the_goal_is_the_average_only_for_a_shot_below_it():
    text = report.practise_text(shot("smash", 1.2))
    assert "The goal: get down to the average of all players, 10.0%." in text
    assert "goal" not in report.practise_text(shot("smash", 0.9))  # already better than the average


def test_few_shots_come_with_a_warning():
    few = player_summary.MIN_PLAN_SHOTS - 1
    assert "less certain" in report.strong_text(shot("smash", 0.8, shots=few))
    assert "less certain" not in report.strong_text(shot("smash", 0.8, shots=few + 1))


def test_a_player_with_shots_has_a_report(page):
    lob = {**shot("lob", None), "all_players_error_pct": 0.0}  # no player errs on it
    page["shots"] = [shot("smash", 1.2), shot("serve", 0.5), lob]
    page["weak"] = "smash"
    page["court"] = {**PAGE["court"], "smash": {"squares": [1] * 400, "zones": [1] * 9}}
    assert report.make("P52").startswith(b"%PDF")


def test_a_player_without_shots_still_has_one(page):
    assert report.make("P52").startswith(b"%PDF")
