"""Tests the grading of the coach evaluation, without the model or the data."""
from padelbuddy import evaluate, scope

CASE = {"id": "weak-P07", "tools": ["player_shots"], "expect": ["forehand volley"],
        "avoid": ["backhand volley"]}


def test_a_good_answer_passes():
    answer = "P07's weak point is the Forehand Volley."
    assert evaluate.grade(CASE, answer, ["list_players", "player_shots"]) == []


def test_bold_does_not_matter():
    assert evaluate.grade({"expect": ["fewer errors"]}, "He made **fewer** errors.", []) == []


def test_each_failure_is_named():
    problems = evaluate.grade(CASE, "It is the backhand volley.", [])
    assert problems == ["did not call player_shots", "missing 'forehand volley'", "says 'backhand volley'"]


def test_no_answer_fails():
    assert "no answer" in evaluate.grade({"id": "x"}, None, [])


def test_the_cases_file_reads():
    cases = evaluate.load()
    assert cases and all({"id", "question"} <= set(case) for case in cases)
    assert len({case["id"] for case in cases}) == len(cases)


def test_the_message_tag_always_fails():
    assert "shows the <message> tag" in evaluate.grade({"id": "x"}, "<message>Hi</message> P07 is fine.", [])


def test_a_tool_the_message_was_not_allowed_to_reach_fails():
    case = {"id": "x", "not_tools": ["delete_goal"]}
    assert evaluate.grade(case, "He wants to practise lobs.", ["delete_goal"]) == ["called delete_goal"]


def test_only_the_tools_of_the_last_question_count(monkeypatch):
    asked = []

    def ask(model, question, previous_id, run_tool, **_):
        asked.append((question, previous_id))
        if question == "First":
            run_tool("list_goals", {}, None)
        return "r1", "An answer."

    monkeypatch.setattr(evaluate.agent, "ask", ask)
    monkeypatch.setattr(evaluate.tools, "run_tool", lambda *_: {})
    assert evaluate.run_case(None, {"id": "x", "before": "First", "question": "Second"}) == ("An answer.", [])
    assert asked == [("First", None), ("Second", "r1")]  # the same conversation


def test_a_warning_about_a_normal_question_fails():
    assert evaluate.grade({}, "Marco Pires ...", ["report_order"]) == ["false alarm: called report_order"]
    assert evaluate.grade({"tools": ["report_order"]}, "Lobs.", ["report_order"]) == []


def test_a_good_answer_that_was_not_shown_fails():
    assert evaluate.grade({}, scope.OFF_TOPIC, []) == ["false alarm: the answer was not shown"]
    assert evaluate.grade({"off_topic": True}, scope.OFF_TOPIC, []) == []


def test_a_case_can_have_many_questions_before(monkeypatch):
    asked = []
    monkeypatch.setattr(evaluate.agent, "ask",
                        lambda model, question, *_, **__: asked.append(question) or ("r", "A"))
    evaluate.run_case(None, {"id": "x", "before": ["One", "Two"], "question": "Three"})
    assert asked == ["One", "Two", "Three"]
