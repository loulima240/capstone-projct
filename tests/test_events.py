"""Tests how the saved results become tournaments and leagues, without a key, network or games data."""
import pytest

from padelbuddy import events, results_page, store, tools
from padelbuddy.schemas import Match, ResultsPhoto, SetScore

A, B, C, D = ["Ana", "Rui"], ["Eva", "Tom"], ["Rita", "Joel"], ["Bia", "Carl"]

def make_photo(event, *matches):
    return ResultsPhoto(kind="tournament", event=event, matches=[
        Match(team_1=first, team_2=second, round=round_name, winner="not shown", sets=[
            SetScore(team_1=int(a), team_2=int(b)) for a, b in (games.split("-") for games in score.split())])
        for round_name, first, second, score in matches])

def save(photo, kind, day="2026-12-13"):
    assert results_page.save_everyone(photo, day, results_page.all_matches(photo), [], kind) == []

def saved_events():
    return events.make_events(store.make_results().all_results())

CUP = make_photo("Open de Inverno", ("Meia-final", C, D, "6-4 6-4"), ("Meia-final", B, A, "3-6 6-4 8-10"),
                 ("Final", A, C, "6-3 6-4"))

@pytest.mark.parametrize("text, name", [
    ("Quartos", "Quarter-finals"), ("Quartos de final", "Quarter-finals"), ("Meias-finais", "Semi-finals"),
    ("semi-final", "Semi-finals"), ("Oitavos de final", "Round of 16"), ("FINAL", "Final"),
    ("3.º lugar", "Third place"), ("Grupo A", None), ("Jornada 4", None), ("Campo 1", None), (None, None)])
def test_the_rounds_are_known_in_english_and_portuguese(text, name):
    assert events.stage(text) == name

@pytest.mark.parametrize("event, rounds, kind", [
    ("Liga de Outono - Jornada 4", [None], "league"), ("Campeonato Interno", ["Grupo A"], "league"),
    ("Clube", ["Grupo A", "Grupo B"], "league"),
    ("Torneio de Natal", ["Grupo A"], "tournament"), ("Taça das Vindimas 2026", ["Final"], "tournament"),
    (None, ["Meia-final", "Final"], "tournament"),
    ("PADEL CLUB ALVALADE", ["FINAL"], "match"),
    ("Open de Inverno", ["Final"], "tournament"), ("Club game", [""], "match"), (None, [None], "match")])
def test_the_kind_is_guessed_from_the_name_and_then_from_the_rounds(event, rounds, kind):
    assert events.guess_kind(event, rounds) == kind

def test_the_four_copies_of_a_match_count_once(offline):
    save(CUP, "tournament")
    assert len(store.make_results().all_results()) == 12
    (event,) = saved_events()
    assert (event["name"], event["matches"], len(event["players"])) == ("Open de Inverno", 3, 8)

def test_the_draw_puts_each_semi_final_next_to_the_side_of_its_winner(offline):
    save(CUP, "tournament")
    draw = saved_events()[0]["knockout"]
    semi_finals, final = draw["columns"]
    assert draw["joined"] and [column["name"] for column in draw["columns"]] == ["Semi-finals", "Final"]
    assert [match["pairs"] for match in semi_finals["matches"]] == [[B, A], [C, D]]  # Ana is first now
    assert final["matches"][0]["sets"] == [[6, 3], [6, 4]]

def test_the_champions_come_from_the_final(offline):
    save(CUP, "tournament")
    champions = saved_events()[0]["champions"]
    assert champions["names"] == A
    assert (champions["played"], champions["won"]) == (2, 2)
    assert (champions["sets_won"], champions["sets_lost"]) == (4, 1)

def test_a_draw_with_a_match_out_of_place_shows_every_match_without_lines(offline):
    save(make_photo("Open", ("Quartos", A, B, "6-1 6-1"), ("Final", C, D, "6-1 6-1")), "tournament")
    draw = saved_events()[0]["knockout"]
    assert not draw["joined"] and [len(column["matches"]) for column in draw["columns"]] == [1, 1]

def test_a_group_is_ordered_by_matches_then_sets_then_games(offline):
    save(make_photo("Cup", ("Grupo A", A, B, "6-4 6-4"), ("Grupo A", B, C, "6-0 6-0"),
                    ("Grupo A", C, A, "7-6 4-6 10-8"), ("Grupo B", D, ["Gil", "Zé"], "6-1 6-1")),
         "tournament")
    first, second = saved_events()[0]["groups"]
    # each pair won one match
    assert [(row["names"], row["won"], row["sets_won"] - row["sets_lost"], row["games"])
            for row in first["table"]] == [
                (sorted(A), 1, 1, 4), (sorted(B), 1, 0, 8), (sorted(C), 1, -1, -12)]
    assert second["name"] == "Grupo B" and saved_events()[0]["champions"] is None

def test_the_matchdays_of_a_league_are_together_and_players_who_change_partner_have_their_own_row(offline):
    save(make_photo("Liga de Outono - Jornada 1", (None, A, B, "6-4 6-4")), "league", "2026-11-14")
    save(make_photo("Liga de Outono - Jornada 2", (None, ["Ana", "Eva"], ["Rui", "Tom"], "6-4 6-4")),
         "league", "2026-11-21")
    (event,) = saved_events()
    assert (event["name"], event["from"], event["to"]) == ("Liga de Outono", "2026-11-14", "2026-11-21")
    (group,) = event["groups"]
    assert [match["round"] for match in group["matches"]] == ["Jornada 1", "Jornada 2"]
    assert group["table"][0]["names"] == ["Ana"] and group["table"][0]["won"] == 2

def test_two_editions_of_a_tournament_are_two_events(offline):
    save(CUP, "tournament", "2026-06-13")
    save(CUP, "tournament", "2026-12-13")
    assert [event["to"] for event in saved_events()] == ["2026-12-13", "2026-06-13"]

def test_results_saved_before_the_kinds_still_open(offline):
    save(CUP, "tournament")
    old = [{name: value for name, value in row.items() if name != "type"}
           for row in store.make_results().all_results()]
    old.append({"id": 99, "player": "P07", "name": "Ana", "date": "2026-12-01", "event": None, "round": "",
                "partner": "Rui", "opponents": "Eva, Tom", "score": "6-1 6-1", "won": True})
    (event,) = events.make_events(old)
    assert event["kind"] == "tournament" and 99 not in event["ids"]

def test_an_event_is_found_after_one_of_its_matches_changes_name(offline):
    save(CUP, "tournament")
    ids = [row["id"] for row in store.make_results().all_results()]
    fields = {name: store.make_results().all_results()[0][name] for name in results_page.FIELDS}
    assert results_page.correct(1, {**fields, "event": "Another Open"}, None, ids) == []
    found = saved_events()
    assert len(found) == 2 and events.find(found, ids)["name"] == "Open de Inverno"
    assert events.find(found, []) is None and events.find([], ids) is None

def test_the_coach_does_not_get_the_kind(offline):
    save(CUP, "tournament")
    assert "type" not in tools.list_results(tools.ListResults(player="Ana"))["results"][0]
    assert store.make_results().all_results()[0]["type"] == "tournament"

def test_an_old_result_with_only_a_final_is_a_normal_match(offline):
    save(make_photo("Padel Club Alvalade", ("FINAL", A, B, "6-7 6-2 7-5")), "match")
    old = [{name: value for name, value in row.items() if name != "type"}
           for row in store.make_results().all_results()]
    assert len(old) == 4 and events.make_events(old) == []
