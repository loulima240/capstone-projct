"""Tests the playing styles with 30 made-up players, without real data, a key or network."""
import pandas as pd
import pytest

from padelbuddy import coach_page, features, styles, tools

# For each style, how many shots of each type a player hits, always with some serves.
GAMES = {
    "net": {"serve": 20, "forehand_volley": 45, "overhead": 20, "smash": 5, "forehand_lob": 8,
            "forehand": 22},
    "balanced": {"serve": 20, "forehand_volley": 34, "overhead": 16, "smash": 4, "forehand_lob": 12,
                 "forehand": 34},
    "back": {"serve": 20, "forehand_volley": 24, "overhead": 11, "smash": 2, "forehand_lob": 16,
             "forehand": 47},
}


def tables(players):
    """Returns the tables with this many players of each style. Every player is a little different."""
    names = [(f"{style}{i}", style, i) for style in GAMES for i in range(players)]
    shots = [{"jogador": player, "pancada": shot, "pancadas": count * 10 + i, "erros": 0, "winners": 0}
             for player, style, i in names for shot, count in GAMES[style].items()]
    return {"pancadas_por_tipo": pd.DataFrame(shots)}


@pytest.fixture(autouse=True)
def thirty_players(monkeypatch):
    use(monkeypatch, 10)
    yield
    styles.groups.cache_clear()


def use(monkeypatch, players):
    made = tables(players)
    monkeypatch.setattr(features, "table", made.get)
    monkeypatch.setattr(tools, "unknown_player", lambda player: None)
    styles.groups.cache_clear()


def test_each_player_is_in_the_group_of_their_style():
    _, _, style = styles.groups()
    assert all(player.startswith(found) for player, found in style.items())


def test_the_shares_leave_out_the_serve_and_add_up_to_100():
    shares = styles.shares()
    assert list(shares.columns) == styles.FEATURES
    assert shares.sum(axis=1).round(6).eq(100).all()


def test_a_player_gets_the_style_and_who_plays_like_them():
    found = styles.player_style("net3")
    assert (found["style"], found["players_with_this_style"], found["players_compared"]) == ("net", 10, 30)
    similar = [row["player"] for row in found["similar"]]
    assert len(similar) == 3 and "net3" not in similar
    assert {row["style"] for row in found["similar"]} == {"net"}


def test_playing_more_does_not_change_the_style(monkeypatch):
    made = tables(10)
    shots = made["pancadas_por_tipo"]
    shots.loc[shots["jogador"] == "back1", "pancadas"] *= 50
    monkeypatch.setattr(features, "table", made.get)
    styles.groups.cache_clear()
    assert styles.player_style("back1")["style"] == "back"


def test_no_style_without_shots_or_with_few_players(monkeypatch):
    assert styles.player_style("nobody") is None
    use(monkeypatch, 2)
    assert styles.player_style("net1") is None
    result = tools.run_tool("player_style", {"player": "net1"}, confirm=None)
    assert result["style"] is None and "Too few" in result["note"]
    assert coach_page.chart("player_style", {"player": "net1"}, result) is None


def test_the_coach_gets_the_style_and_the_page_a_chart():
    result = tools.run_tool("player_style", {"player": "back2"}, confirm=None)
    assert result["style"] == "back" and "not good or bad" in result["about_styles"]
    chart = coach_page.chart("player_style", {"player": "back2"}, result)
    assert [bar[0] for bar in chart["bars"]] == styles.FEATURES
