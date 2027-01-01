"""Tests the tools with two small games, without real data, a key or network."""
import pandas as pd
import pytest

from padelbuddy import config, data, features, names, store, tools

SEATS = ["player1", "player2", "player3", "player4"]

@pytest.fixture(autouse=True)
def two_games(offline, tmp_path, monkeypatch):
    # In G1, P1 and P2 beat P3 and P4 by 2 points to 1. In G2, P1 and P3 lose to P2 and P4 by 0 to 1.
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
        "winner": [True, False, False], "velocidade_bola_kmh": [80.0, 70.0, 40.0],
        "adversario_atras": [True, False, None]})
    path = tmp_path / "padel_games.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, frame in {"jogos": jogos, "jogadores": jogadores, "rallies": rallies,
                            "pancadas": pancadas}.items():
            frame.to_excel(writer, sheet_name=name, index=False)
    monkeypatch.setattr(config, "GAMES_FILE", path)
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

def test_player_shots_names_the_weakest_and_the_most_errors(monkeypatch):
    # P1 hits 200 forehands with 20 errors, and 50 smashes with 10. P2 makes few errors in both.
    rows = [("P1", "forehand", 200, 20), ("P1", "smash", 50, 10),
            ("P2", "forehand", 200, 10), ("P2", "smash", 200, 5)]
    shots = pd.DataFrame(rows, columns=["jogador", "pancada", "pancadas", "erros"])
    shots = shots.assign(relatorio="G1", winners=0, velocidade_total=50.0, com_velocidade=1, respostas=1,
                         respostas_atras=1)
    seats = features.table("jogadores")
    monkeypatch.setattr(features, "table", lambda name: seats if name == "jogadores" else shots)
    result = run("player_shots", {"player": "P1"})
    assert (result["weakest_shot"], result["most_errors_in_total"]) == ("smash", "forehand")
    assert result["strongest_shot"] is None  # both have more errors than the average

def test_player_shots_names_the_strongest_shot(monkeypatch):
    shots = pd.DataFrame([("P1", "forehand", 200, 5), ("P1", "smash", 50, 10), ("P2", "forehand", 200, 20),
                          ("P2", "smash", 200, 5)], columns=["jogador", "pancada", "pancadas", "erros"])
    shots = shots.assign(relatorio="G1", winners=0, velocidade_total=50.0, com_velocidade=1, respostas=1,
                         respostas_atras=1)
    seats = features.table("jogadores")
    monkeypatch.setattr(features, "table", lambda name: seats if name == "jogadores" else shots)
    assert run("player_shots", {"player": "P1"})["strongest_shot"] == "forehand"

def test_player_shots_names_no_weakest_with_too_few_shots():
    assert run("player_shots", {"player": "P1"})["weakest_shot"] is None  # two smashes and a backhand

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
    # P3 and P4 lost to P1 in G1, and P2 and P4 beat P1 in G2.
    assert {row["opponent"]: (row["games"], row["won_games"]) for row in rows} == {
        "P2": (1, 0), "P3": (1, 1), "P4": (2, 1)}

def test_head_to_head_gives_the_record_and_each_game():
    result = run("head_to_head", {"player": "P1", "opponent": "P4"})
    assert (result["record"]["games"], result["record"]["won_games"]) == (2, 1)
    assert [(g["date"], g["won"], g["partner"]) for g in result["games"]] == [
        ("2026-09-01", False, ["P3"]), ("2026-03-01", True, ["P2"])]

def test_head_to_head_when_the_two_never_met(monkeypatch):
    nobody = tools.games_against("P1").iloc[:0]
    monkeypatch.setattr(tools, "games_against", lambda player: nobody)
    result = run("head_to_head", {"player": "P1", "opponent": "P4"})
    assert result["games"] == [] and result["record"]["games"] == 0

def test_the_plan_leaves_out_the_shots_played_too_few_times(monkeypatch):
    shot = {"error_pct": 9.0, "error_vs_average": 1.5, "winner_pct": 8.0, "all_players_winner_pct": 4.0}
    shots = [{**shot, "shot_type": "overhead", "shots": 900}, {**shot, "shot_type": "serve", "shots": 90}]
    monkeypatch.setattr(tools, "player_shots", lambda args: {"shots": shots})
    result = tools.best_and_worst_shots("P1")
    assert [s["shot_type"] for s in result["most_errors"]] == ["overhead"]
    assert [s["winners_vs_average"] for s in result["most_winners"]] == [2.0]
    shots[0]["winner_pct"] = 3.0  # fewer winners than the average player, so not a shot to be afraid of
    assert tools.best_and_worst_shots("P1")["most_winners"] == []

def test_a_shot_with_no_measured_speed_has_none():
    shots = data.table("pancadas_por_tipo")
    shots[["velocidade_total", "com_velocidade"]] = 0
    assert {s["avg_ball_speed_kmh"] for s in run("player_shots", {"player": "P1"})["shots"]} == {None}

def test_the_plan_works_when_nobody_wins_with_a_shot(monkeypatch):
    shot = {"shot_type": "lob", "shots": 900, "error_pct": 9.0, "error_vs_average": 1.5, "winner_pct": 0.0,
            "all_players_winner_pct": 0.0}
    monkeypatch.setattr(tools, "player_shots", lambda args: {"shots": [shot]})
    result = tools.best_and_worst_shots("P1")
    assert [s["shot_type"] for s in result["most_errors"]] == ["lob"] and result["most_winners"] == []

def test_how_often_the_opponents_hit_the_next_shot_from_the_back():
    shots = {s["shot_type"]: s for s in run("player_shots", {"player": "P1"})["shots"]}
    assert shots["smash"]["opponents_back_pct"] == shots["smash"]["all_players_opponents_back_pct"] == 50.0
    assert shots["backhand"]["opponents_back_pct"] is None  # nobody hit after it

def test_the_serve_does_not_say_where_the_opponents_hit_from():
    shots = data.table("pancadas_por_tipo")
    shots.loc[shots["pancada"] == "smash", "pancada"] = "serve"
    serve = next(s for s in run("player_shots", {"player": "P1"})["shots"] if s["shot_type"] == "serve")
    assert serve["opponents_back_pct"] is None and serve["all_players_opponents_back_pct"] is None

def test_a_winner_on_the_serve_is_called_an_ace():
    assert "ace" in run("player_shots", {"player": "P1"})["about_serve"]

def test_a_lob_is_not_judged_by_its_winners(monkeypatch):
    about = run("player_shots", {"player": "P1"})["about_lobs"]
    assert "not meant to win the point" in about and "opponents_back_pct" in about
    shot = {"shots": 900, "error_pct": 0.0, "error_vs_average": None, "winner_pct": 8.0,
            "all_players_winner_pct": 4.0}
    shots = [{**shot, "shot_type": "forehand_lob"}, {**shot, "shot_type": "smash"}]
    monkeypatch.setattr(tools, "player_shots", lambda args: {"shots": shots})
    assert [s["shot_type"] for s in tools.best_and_worst_shots("P1")["most_winners"]] == ["smash"]

def test_head_to_head_needs_two_different_known_players():
    assert "same person" in run("head_to_head", {"player": "P1", "opponent": "P1"})["error"]
    assert "Call list_players" in run("head_to_head", {"player": "P1", "opponent": "P99"})["error"]

def test_a_pair_needs_two_different_players():
    assert "same person" in run("pair_results", {"player_a": "P1", "player_b": "P1"})["error"]

def test_an_unknown_player_says_where_to_look():
    assert "Call list_players" in run("player_movement", {"player": "P99"})["error"]

def test_goals_are_saved_listed_and_ids_never_reused():
    run("add_goal", {"player": "P1", "goal": "Fewer smash errors"})
    run("delete_goal", {"id": 1})
    saved = run("add_goal", {"player": "P1", "goal": "More lobs"})["saved"]
    assert saved["id"] == 2
    assert [g["goal"] for g in run("list_goals", {"player": "P1"})["goals"]] == ["More lobs"]

def test_a_new_player_with_an_account_can_save_goals():
    goal = {"player": "Ana Silva", "goal": "More lobs"}
    assert "no player" in run("add_goal", goal)["error"]
    store.make_club().save_person("Ana Silva", {})
    assert run("add_goal", goal)["saved"]["name"] == "Ana Silva"

def test_a_player_with_only_photos_is_told_to_create_an_account():
    store.make_results().add_result({"player": "Ana", "score": "6-4 6-4", "won": True})
    assert "needs an account" in run("add_goal", {"player": "Ana", "goal": "More lobs"})["error"]
    assert run("list_goals", {})["goals"] == []

def test_the_name_is_there_even_without_goals(monkeypatch):
    monkeypatch.setitem(names.NAMES, "P1", "Test Player")
    assert run("list_goals", {"player": "P1"}) == {"player": "Test Player", "goals": []}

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
    result = run("delete_goal", {"id": 1}, answer=None)  # like the web page before the click
    assert result["deleted"] is False and "Yes and No" in result["reason"]
    assert len(run("list_goals", {})["goals"]) == 1

def test_list_results_counts_wins_for_one_player():
    results = store.make_results()
    results.add_result({"player": "P1", "score": "6-3 6-2", "won": True})
    results.add_result({"player": "P1", "score": "3-6 4-6", "won": False})
    results.add_result({"player": "P2", "score": "6-0 6-0", "won": True})
    answer = run("list_results", {"player": "P1"})
    assert (answer["won"], answer["lost"], len(answer["results"])) == (1, 1, 2)

def test_list_results_names_the_saved_players_when_none_match():
    store.make_results().add_result({"player": "João Air...", "score": "6-3 6-2", "won": True})
    assert "Saved: João Air..." in run("list_results", {"player": "João"})["error"]

def save_results():
    results = store.make_results()
    for player, score in (("Vasco", "6-3 6-2"), ("Vasco", "3-6 4-6"), ("Ana", "6-0 6-0")):
        results.add_result({"player": player, "date": "2026-12-19", "opponents": "Eva, Tom",
                            "score": score, "won": True})

def left():
    return [r["id"] for r in store.make_results().all_results()]

def delete_as(owner, arguments, answer=True):
    return tools.run_tool("delete_results", arguments, lambda question: answer, owner)

def test_results_are_deleted_only_after_a_yes():
    save_results()
    assert delete_as("Vasco", {"player": "Vasco"}, answer=False)["deleted"] is False
    waiting = delete_as("Vasco", {"player": "Vasco"}, answer=None)
    assert waiting["deleted"] is False and "Yes and No" in waiting["reason"]
    assert left() == [1, 2, 3]
    assert delete_as("Vasco", {"player": "Vasco"})["deleted"] == 2
    assert left() == [3]  # the other player keeps theirs

def test_the_question_shows_every_result_a_yes_deletes():
    save_results()
    asked = []
    tools.run_tool("delete_results", {"player": "Vasco"}, asked.append, "Vasco")
    assert asked == ["Delete these 2 saved results of Vasco?\n2026-12-19: 6-3 6-2, against Eva, Tom\n"
                     "2026-12-19: 3-6 4-6, against Eva, Tom"]

def test_only_some_results_of_a_player_can_be_deleted():
    save_results()
    assert delete_as("Vasco", {"player": "Vasco", "ids": [2]})["deleted"] == 1
    assert left() == [1, 3]

@pytest.mark.parametrize("owner, arguments, problem", [
    (None, {"player": "Vasco"}, "not signed in"),
    (None, {"player": "Vasco"}, "delete them in Results"),  # Profile is only for signing in
    ("Ana", {"player": "Vasco"}, "only Vasco, signed in"),
    ("Ana", {"player": "Vasco", "owner": "Vasco"}, "only Vasco, signed in"),  # the model cannot choose it
    ("Vasco", {"player": "Vasco", "ids": [1, 3]}, "no saved result with id 3"),  # 3 is Ana's
    ("Vasco", {"player": "Vasco", "ids": []}, "Invalid ids"),  # an empty list is not "all of them"
    ("Bia", {"player": "Bia"}, "Saved: Ana, Vasco"),
    ("Vasco", {}, "Invalid player")])
def test_a_wrong_delete_of_results_deletes_nothing(owner, arguments, problem):
    save_results()
    assert problem in delete_as(owner, arguments)["error"]
    assert left() == [1, 2, 3]

def test_goals_plans_and_saved_results_are_all_the_coach_can_delete():
    deletes = {name for name in tools.TOOLS if "delete" in name}
    assert deletes == tools.ASK_FIRST == {"delete_goal", "delete_game_plan", "delete_results"}

def test_a_huge_goal_is_refused_and_a_long_one_is_saved(monkeypatch):
    marked = []  # what the trace shows as an error
    monkeypatch.setattr(tools.tracing, "tool_failed", marked.append)
    assert "too long" in run("add_goal", {"player": "P1", "goal": "a" * (config.MAX_TEXT + 1)})["error"]
    assert marked == ["invalid_arguments"]
    assert "saved" in run("add_goal", {"player": "P1", "goal": "a" * config.MAX_TEXT})

def test_an_empty_goal_is_refused():
    assert "Invalid goal" in run("add_goal", {"player": "P1", "goal": "  "})["error"]
    assert run("list_goals", {})["goals"] == []

PLAN = {"opponents": ["P2", "P3"], "day": "2099-01-02", "plan": "Lob more, and play low to P2's backhand."}

def plan_as(owner, name, arguments, answer=True):
    return tools.run_tool(name, arguments, lambda question: answer, owner)

def test_a_game_plan_is_saved_listed_and_deleted_after_a_yes():
    saved = plan_as("P1", "save_game_plan", PLAN)["saved"]
    earlier = plan_as("P1", "save_game_plan", {**PLAN, "day": "2099-01-01"})["saved"]
    assert plan_as("P1", "list_game_plans", {})["plans"] == [earlier, saved]  # the next match first
    assert plan_as("P1", "delete_game_plan", {"id": saved["id"]}, answer=False)["deleted"] is False
    assert plan_as("P1", "delete_game_plan", {"id": saved["id"]})["deleted"] == saved
    assert plan_as("P1", "list_game_plans", {})["plans"] == [earlier]

def test_nobody_sees_or_deletes_the_plans_of_another_player():
    saved = plan_as("P1", "save_game_plan", PLAN)["saved"]
    assert plan_as("P2", "list_game_plans", {})["plans"] == []
    assert "has no game plan" in plan_as("P2", "delete_game_plan", {"id": saved["id"]})["error"]
    assert plan_as("P1", "list_game_plans", {})["plans"] == [saved]

@pytest.mark.parametrize("name, arguments", [
    ("save_game_plan", PLAN), ("list_game_plans", {}), ("delete_game_plan", {"id": 1})])
def test_game_plans_need_an_account(name, arguments):
    assert "not signed in" in plan_as(None, name, arguments)["error"]
    assert store.make_plans().all("P1") == []

@pytest.mark.parametrize("change, problem", [
    ({"day": "2020-01-01"}, "already passed"),
    ({"opponents": ["P1"]}, "not the user"),
    ({"opponents": ["P2", "P2"]}, "different people"),
    ({"opponents": ["P2", "P3", "P4"]}, "Invalid opponents"),
    ({"opponents": ["Nobody"]}, "Nobody"),
    ({"plan": "  "}, "Invalid plan"),
    ({"plan": "a" * (config.MAX_TEXT + 1)}, "too long"),
    ({"owner": "P2", "plan": ""}, "Invalid")])
def test_a_wrong_game_plan_is_not_saved(change, problem):
    assert problem in plan_as("P1", "save_game_plan", {**PLAN, **change})["error"]
    assert store.make_plans().all("P1") == []

def test_with_an_account_the_goals_of_others_are_private():
    run("add_goal", {"player": "P2", "goal": "More lobs"})
    own = store.OwnGoals("P1")
    refused = tools.run_tool("add_goal", {"player": "P2", "goal": "Smash"}, None, "P1", own)
    assert "only has their own goals" in refused["error"]
    assert "saved" in tools.run_tool("add_goal", {"player": "P1", "goal": "Smash"}, None, "P1", own)
    listed = tools.run_tool("list_goals", {"player": "P2"}, None, "P1", own)
    assert listed["goals"] == [] and "private" in listed["note"]
    assert "No goal has id 1" in tools.run_tool("delete_goal", {"id": 1}, lambda q: True, "P1", own)["error"]
