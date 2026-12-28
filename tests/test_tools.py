"""The tools on two small games: no real data, no key, no network."""
import pandas as pd
import pytest

from padelbuddy import config, data, features, store, tools

SEATS = ["player1", "player2", "player3", "player4"]


@pytest.fixture(autouse=True)
def two_games(tmp_path, monkeypatch):
    # G1: P1+P2 beat P3+P4 by 2 points to 1. G2: P1+P3 lose to P2+P4, 0 to 1.
    line_ups = {"G1": ["P1", "P2", "P3", "P4"], "G2": ["P1", "P3", "P2", "P4"]}
    jogos = pd.DataFrame({"relatorio": ["G1", "G2"], "data": pd.to_datetime(["2026-03-01", "2026-09-01"])})
    jogadores = pd.DataFrame([
        {"relatorio": g, "lugar": seat, "jogador": player, "lado": "left" if seat in ("player1", "player3")
         else "right", "distancia": 1000.0, "min_rally": 25.0, "velocidade_media": 5.0,
         "velocidade_max": 15.0, "net": 0.4, "transition": 0.1, "back": 0.5}
        for g, players in line_ups.items() for seat, player in zip(SEATS, players, strict=True)])
    rallies = pd.DataFrame({"relatorio": ["G1", "G1", "G1", "G2"], "equipa_ganha": [1, 1, 2, 2]})
    pancadas = pd.DataFrame({
        "relatorio": ["G1", "G1", "G2"], "jogador": ["P1", "P1", "P1"], "lugar": ["player1"] * 3,
        "bloco": ["b1"] * 3, "rally": ["rally0", "rally1", "rally0"], "ordem": [1, 1, 1],
        "pancada": ["smash", "smash", "backhand"], "erro": [False, True, True],
        "winner": [True, False, False], "velocidade_bola_kmh": [80.0, 70.0, 40.0]})
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in {"jogos": jogos, "jogadores": jogadores, "rallies": rallies,
                            "pancadas": pancadas}.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
    monkeypatch.setattr(config, "MONGODB_URI", "")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    data.load.cache_clear()
    features.tables.cache_clear()
    yield
    data.load.cache_clear()
    features.tables.cache_clear()


def run(name, arguments, answer=True):
    return tools.run_tool(name, arguments, confirm=lambda question: answer)


def test_list_players_counts_the_games():
    players = {p["player"]: p["games"] for p in run("list_players", {})["players"]}
    assert players == {"P1": 2, "P2": 2, "P3": 2, "P4": 2}


def test_list_players_counts_the_games_on_each_side():
    p3 = next(p for p in run("list_players", {})["players"] if p["player"] == "P3")
    assert (p3["games_left"], p3["games_right"]) == (1, 1)  # left in G1, right in G2


def test_list_players_names_the_new_players():
    store.make_results().add_result({"player": "Afonso", "score": "6-4 6-4", "won": True})
    assert run("list_players", {})["new_players"] == ["Afonso"]


def test_player_shots_by_type():
    smash = run("player_shots", {"player": "P1"})["shots"][0]
    assert (smash["shot_type"], smash["shots"]) == ("smash", 2)
    assert (smash["error_pct"], smash["winner_pct"]) == (50.0, 50.0)


def test_player_shots_compares_errors_with_everyone():
    smash = run("player_shots", {"player": "P1"})["shots"][0]
    assert smash["error_vs_average"] == 1.0  # P1 hit every smash in the data


def test_player_shots_between_dates():
    result = run("player_shots", {"player": "P1", "since": "2026-06-01"})
    assert result["games"] == 1
    assert [s["shot_type"] for s in result["shots"]] == ["backhand"]


def test_pair_results_together_and_apart():
    result = run("pair_results", {"player_a": "P1", "player_b": "P2"})
    assert result["together"] == {"games": 1, "won_games": 1, "won_points_pct": pytest.approx(66.7, 0.1)}
    assert result["P1_with_other_partners"]["won_games"] == 0


def test_player_partners_in_one_call():
    result = run("player_partners", {"player": "P1"})
    partners = {row["partner"]: (row["games"], row["won_games"]) for row in result["partners"]}
    assert partners == {"P2": (1, 1), "P3": (1, 0)}
    assert result["overall"]["games"] == 2


def test_player_opponents_counts_only_the_other_team():
    rows = run("player_opponents", {"player": "P1"})["opponents"]
    # P3 and P4 lost to P1 in G1; P2 and P4 beat P1 in G2.
    assert {row["opponent"]: (row["games"], row["won_games"]) for row in rows} == {
        "P2": (1, 0), "P3": (1, 1), "P4": (2, 1)}


def test_head_to_head_gives_the_record_and_who_played_with_whom():
    result = run("head_to_head", {"player": "P1", "opponent": "P4"})
    assert result["record_of_the_player"]["won_games"] == 1
    assert [(g["date"], g["won"], g["partner"], g["opponents_partner"]) for g in result["games"]] == [
        ("2026-09-01", False, "P3", "P2"), ("2026-03-01", True, "P2", "P3")]


def test_head_to_head_leaves_out_the_shots_played_too_few_times(monkeypatch):
    # P1 hit 2 smashes and 1 backhand, and nobody else hit any
    arguments = {"player": "P1", "opponent": "P4"}
    assert run("head_to_head", arguments)["shots"]["player"]["most_errors_on"] == []
    monkeypatch.setattr(tools.player_summary, "MIN_PLAN_SHOTS", 1)
    monkeypatch.setattr(tools.player_summary, "MIN_SHOTS", 1)
    monkeypatch.setattr(tools, "player_shots", lambda args: {"shots": [
        {"shot_type": "smash", "shots": 2, "error_pct": 50.0, "error_vs_average": 2.0,
         "winner_pct": 50.0, "all_players_winner_pct": 25.0}]})
    shots = run("head_to_head", arguments)["shots"]["player"]
    assert shots["most_errors_on"][0]["shot_type"] == "smash"
    assert shots["most_winners_with"][0]["winners_vs_average"] == 2.0


def test_head_to_head_still_answers_when_the_two_never_met(monkeypatch):
    monkeypatch.setattr(tools, "against", lambda player, real=tools.against: real(player).iloc[:0])
    result = run("head_to_head", {"player": "P1", "opponent": "P4"})
    assert result["games"] == [] and result["record_of_the_player"]["games"] == 0
    assert result["overall"]["opponent"]["games"] == 2  # what is known of the opponent is still there


def test_head_to_head_needs_two_different_known_players():
    assert "same person" in run("head_to_head", {"player": "P1", "opponent": "P1"})["error"]
    assert "Call list_players" in run("head_to_head", {"player": "P1", "opponent": "P99"})["error"]


def test_an_unknown_player_says_where_to_look():
    assert "Call list_players" in run("player_movement", {"player": "P99"})["error"]


def test_goals_are_saved_listed_and_ids_never_reused():
    run("add_goal", {"player": "P1", "goal": "Fewer smash errors"})
    run("delete_goal", {"id": 1})
    saved = run("add_goal", {"player": "P1", "goal": "More lobs"})["saved"]
    assert saved["id"] == 2
    assert [g["goal"] for g in run("list_goals", {"player": "P1"})["goals"]] == ["More lobs"]


def test_delete_asks_first_and_a_no_deletes_nothing():
    run("add_goal", {"player": "P1", "goal": "Fewer smash errors"})
    result = run("delete_goal", {"id": 1}, answer=False)
    assert result["deleted"] is False
    assert len(run("list_goals", {})["goals"]) == 1


def test_run_tool_never_raises():
    assert "There is no tool" in run("book_court", {})["error"]
    assert "Invalid player" in run("player_movement", {})["error"]



def test_delete_waits_when_the_answer_has_not_come():
    run("add_goal", {"player": "P1", "goal": "Fewer smash errors"})
    result = run("delete_goal", {"id": 1}, answer=None)  # the web page: no click yet
    assert result["deleted"] is False and "Yes and No" in result["reason"]
    assert len(run("list_goals", {})["goals"]) == 1


def test_list_results_counts_wins_for_one_player():
    from padelbuddy import store
    results = store.make_results()
    results.add_result({"player": "P1", "score": "6-3 6-2", "won": True})
    results.add_result({"player": "P1", "score": "3-6 4-6", "won": False})
    results.add_result({"player": "P2", "score": "6-0 6-0", "won": True})
    answer = run("list_results", {"player": "P1"})
    assert (answer["won"], answer["lost"], len(answer["results"])) == (1, 1, 2)


def test_list_results_names_the_saved_players_when_none_match():
    store.make_results().add_result({"player": "João Air...", "score": "6-3 6-2", "won": True})
    assert "Saved: João Air..." in run("list_results", {"player": "João"})["error"]
