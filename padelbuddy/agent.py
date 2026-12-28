"""
The coach agent: the loop that lets the model call the tools.

Follows the Week 5 agent.py, walked through step by step in Week 6:
- the instruction (prompts.py) is built for every message: the date changes, and the model cannot know it;
- ask() sends one message, runs every call the model asks for, in order, sends the results
  back, and stops when a reply holds no call, or after config.MAX_ROUNDS rounds;
- the tool log says what was done, whatever the reply says.
"""
import json

from padelbuddy import config, prompts, tools, tracing
from padelbuddy.llm import ClaudeModel, explain

# How a reply opens when the model returned a working note or raw data instead of an answer.
NOTES = ("(", "_", "{", "[", "No tool call", "id=", "data:")


def unfinished(text):
    return len(text) < 12 or text.startswith(NOTES)


def confirm(question):
    # The terminal version. A web page cannot wait at input(): Week 6 asks with buttons there.
    return input(f"  {question} [y/n] ").strip().lower() == "y"


def ask(model, message, previous_id, confirm=confirm, log=print, run_tool=None, conversation_id=None):
    """One message through the loop, as one trace (Week 7). Returns the id of the last reply and
    the answer (None if none). The web page passes its own run_tool, to keep each question for
    its Yes/No buttons, and a conversation_id that groups its messages in Langfuse."""
    turn = {"outcome": None, "rounds": 0, "reply": None}
    with tracing.agent_turn(message, conversation_id) as span:
        try:
            return _loop(model, message, previous_id, confirm, log, run_tool or tools.run_tool, turn)
        finally:
            tracing.end_turn(span, turn["outcome"], turn["rounds"], turn["reply"])


def _loop(model, message, previous_id, confirm, log, run_tool, turn):
    system = prompts.coach_instruction()
    reply = model.send_text(f"<message>{message}</message>", previous_id, system)
    rounds, nudged = 0, False
    while True:
        # Decide on the calls, never on the text: it can hold a sentence written before a call.
        if not reply.calls:
            if reply.status != "completed":
                log(f"  [the reply stopped early ({reply.status}): the tool log above is what was done]")
                turn["outcome"] = "stopped_early"
                return reply.id, None
            text = reply.text.strip()
            if unfinished(text) and not nudged:
                nudged = True
                reply = model.send_text(prompts.NUDGE, reply.id, system)
                continue
            if unfinished(text):
                log("  [no usable answer from the model: the tool log above is what was done]")
                turn["outcome"] = "no_answer"
                return reply.id, None
            turn["outcome"], turn["reply"] = "answer", text
            return reply.id, text
        if rounds == config.MAX_ROUNDS:
            log(f"  [stopped after {config.MAX_ROUNDS} tool rounds: the tool log above is what was done]")
            turn["outcome"] = "round_cap"
            return reply.id, None
        rounds += 1
        turn["rounds"] = rounds
        results = []
        # One after another, in the order given: a read must see the writes before it.
        for call in reply.calls:
            with tracing.tool_call(call.name, call.id, call.arguments) as tool_span:
                result = run_tool(call.name, call.arguments, confirm)
                tracing.tool_result(tool_span, result)
            log(f"  [{call.name}] {json.dumps(call.arguments)} -> {json.dumps(result)[:110]}")
            results.append((call.id, result))
        reply = model.send_results(results, reply.id)


def chat():
    # Week 2's chat.py, with the tools: type a message, read the reply, an empty line ends it.
    if not config.API_KEY:  # the class app.py checks the key before anything else
        print("No API key found. Copy .env.example to .env and fill in ANTHROPIC_API_KEY.")
        return
    tracing.setup()  # once, at start: the process's one Langfuse client
    model = ClaudeModel(tools.DECLARATIONS)  # one model for the whole session: it keeps the conversations
    previous = None
    while message := input("you > ").strip():
        try:
            previous, answer = ask(model, message, previous)
        except Exception as error:  # the conversation goes on from the last reply that came
            print(explain(error))
            continue
        if answer:
            print("ai  >", answer)


if __name__ == "__main__":
    # Try it by hand (needs ANTHROPIC_API_KEY in .env and the data in data/):
    #   uv run python -m padelbuddy.agent
    chat()
