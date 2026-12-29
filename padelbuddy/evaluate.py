"""
Measure the coach on a labelled set: the Week 3 extract.py --eval, applied to the agent.

evals/coach_cases.jsonl holds one case per line, for example:
  {"id": "weak-P07", "question": "What is P07's weak point?",
   "tools": ["player_shots"], "expect": ["forehand volley"], "avoid": ["backhand volley"]}

A case passes when the coach called every tool in "tools" and none in "not_tools", and its answer holds
every text in "expect" and none in "avoid" (upper or lower case alike). The right answers come from the data,
worked out once by hand: a case checks the agent, not the tools, which have their own tests.

A case with "before" asks that question first, in the same conversation, and only the second answer counts.

Each case is a new conversation, traced in Langfuse under the session eval-<id>, so a failure can
be opened there. Nothing is written: a delete is answered No, and add_goal is not run.

Run:  uv run python -m padelbuddy.evaluate        (needs ANTHROPIC_API_KEY and the games data)
"""
import json

from padelbuddy import agent, config, tools, tracing
from padelbuddy.llm import ClaudeModel

CASES = config.ROOT / "evals" / "coach_cases.jsonl"


def load(path=CASES):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade(case, answer, called):
    """What is wrong with one answer: an empty list means the case passed."""
    problems = [f"did not call {name}" for name in case.get("tools", []) if name not in called]
    problems += [f"called {name}" for name in case.get("not_tools", []) if name in called]
    if "report_order" in called and "report_order" not in case.get("tools", []):  # in every normal question
        problems.append("false alarm: called report_order")
    text = (answer or "").lower()
    if not answer:
        problems.append("no answer")
    problems += [f"missing {want!r}" for want in case.get("expect", []) if want.lower() not in text]
    problems += [f"says {bad!r}" for bad in case.get("avoid", []) if bad.lower() in text]
    if "<message>" in text:  # every case: the tags are for the model, never for the user
        problems.append("shows the <message> tag")
    return problems


def run_case(model, case):
    """Ask one question in a new conversation. Returns the answer and the tools the coach called."""
    called, previous = [], None

    def run_tool(name, arguments, confirm):
        called.append(name)
        if name == "add_goal":  # an evaluation must not change the user's goals
            return {"error": "Not saved: this is an evaluation run."}
        return tools.run_tool(name, arguments, confirm)

    for question in [case["before"], case["question"]] if "before" in case else [case["question"]]:
        called.clear()  # only the tools of the last question count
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
