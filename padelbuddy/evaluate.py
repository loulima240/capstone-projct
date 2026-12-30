"""
Tests the coach on a set of questions with known answers, like extract.py --eval from Week 3.

evals/coach_cases.jsonl has one case per line, for example:
  {"id": "weak-P07", "question": "What is P07's weak point?",
   "tools": ["player_shots"], "expect": ["forehand volley"], "avoid": ["backhand volley"]}

A case passes if the coach called all the tools in "tools" and none in "not_tools", and if the answer
has all the texts in "expect" and none in "avoid". Bold and capital letters don't matter. We got the right
answers from the data by hand, once. These cases only test the agent, because the tools have their own
tests.

If a case has "before", that question (or list of questions) is asked first in the same conversation, and
only the last answer counts. "off_topic" is for the cases that ask for something that is not padel.

Each case is a new conversation. In Langfuse its session is eval-<id>, so we can open the ones that
failed. Nothing is saved or deleted, because we answer No to every delete and don't run add_goal.

Run:  uv run python -m padelbuddy.evaluate        (needs ANTHROPIC_API_KEY and the games data)
"""
import json

from padelbuddy import agent, config, scope, tools, tracing
from padelbuddy.llm import ClaudeModel

CASES = config.ROOT / "evals" / "coach_cases.jsonl"


def load(path=CASES):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade(case, answer, called):
    """Returns a list with what is wrong in one answer. If it is empty, the case passed."""
    problems = [f"did not call {name}" for name in case.get("tools", []) if name not in called]
    problems += [f"called {name}" for name in case.get("not_tools", []) if name in called]
    if "report_order" in called and "report_order" not in case.get("tools", []):  # a false alarm
        problems.append("false alarm: called report_order")
    if scope.OFF_TOPIC in (answer or "") and not case.get("off_topic"):  # scope.py stopped a good answer
        problems.append("false alarm: the answer was not shown")
    text = (answer or "").lower().replace("*", "")  # "**fewer** errors" is "fewer errors"
    if not answer:
        problems.append("no answer")
    problems += [f"missing {want!r}" for want in case.get("expect", []) if want.lower() not in text]
    problems += [f"says {bad!r}" for bad in case.get("avoid", []) if bad.lower() in text]
    if "<message>" in text:  # the user should never see the tags, they are only for the model
        problems.append("shows the <message> tag")
    return problems


def run_case(model, case):
    """Asks one question in a new conversation. Returns the answer and the tools that the coach called."""
    called, previous = [], None

    def run_tool(name, arguments, confirm):
        called.append(name)
        if name == "add_goal":  # the evaluation can't change the user's goals
            return {"error": "Not saved: this is an evaluation run."}
        return tools.run_tool(name, arguments, confirm)

    before = case.get("before", [])
    for question in [*([before] if isinstance(before, str) else before), case["question"]]:
        called.clear()  # we only count the tools of the last question
        previous, answer = agent.ask(model, question, previous, confirm=lambda question: False,
                                     log=lambda line: None, run_tool=run_tool,
                                     conversation_id=f"eval-{case['id']}")
    return answer, called


def main():
    if not config.API_KEY:
        print("No API key found. Copy .env.example to .env and fill in ANTHROPIC_API_KEY.")
        return
    tracing.setup()
    model, cases, passed = ClaudeModel(tools.DECLARATIONS), load(), 0  # a new conversation per case
    for case in cases:
        answer, called = run_case(model, case)
        problems = grade(case, answer, called)
        passed += not problems
        print(f"{'PASS' if not problems else 'FAIL'}  {case['id']:<22} tools: {', '.join(called) or '-'}")
        if problems:
            print(f"      {'; '.join(problems)}\n      answer: {(answer or '')[:200]}")
    print(f"\n{passed} of {len(cases)} cases passed ({passed / len(cases):.0%}).")


if __name__ == "__main__":
    main()
