"""
The coach agent, with the loop that lets the model call the tools.

It follows the agent.py from Week 5, which Week 6 explains step by step:
- the instruction (prompts.py) is built again for every message, because it has today's date
  and the model has no other way to know it;
- ask() sends one message, runs the calls that the model asks for, in order, and sends the
  results back. It stops when a reply has no calls, or after config.MAX_ROUNDS rounds;
- scope.py checks every answer before we return it, and an answer that is not about padel is replaced;
- the tool log shows what was really done, even if the reply says something else.
"""
import json

from padelbuddy import config, prompts, scope, tools, tracing
from padelbuddy.llm import ClaudeModel, explain

# Some replies are only a working note or raw data, and not an answer. They start like this.
NOTES = ("(", "_", "{", "[", "No tool call", "id=", "data:")


def unfinished(text):
    return len(text) < 12 or text.startswith(NOTES)


def confirm(question):
    # This is for the terminal. A web page can't wait at input(), so there we ask with buttons (Week 6).
    return input(f"  {question} [y/n] ").strip().lower() == "y"


def ask(model, message, previous_id, confirm=confirm, log=print, run_tool=None, conversation_id=None):
    """Sends one message through the loop and records it as one trace (Week 7). Returns the id of the last
    reply and the answer, or None if there was no answer. The web page passes its own run_tool, to keep
    the questions for the Yes/No buttons, and a conversation_id that groups its messages in Langfuse."""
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
        # We look at the calls and not at the text, because the model can write a sentence before a call.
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
            if instead := scope.replacement(text):
                # We go back to the reply before this one, so the model forgets what it wrote and nobody can
                # ask for it again.
                log("  [the answer was not about padel, so it was not shown]")
                turn["outcome"], turn["reply"] = "off_topic", instead
                return previous_id, instead
            turn["outcome"], turn["reply"] = "answer", text
            return reply.id, text
        if rounds == config.MAX_ROUNDS:
            log(f"  [stopped after {config.MAX_ROUNDS} tool rounds: the tool log above is what was done]")
            turn["outcome"] = "round_cap"
            return reply.id, None
        rounds += 1
        turn["rounds"] = rounds
        results = []
        # We run the calls one by one, in order, so that a read sees what was written before it.
        for call in reply.calls:
            with tracing.tool_call(call.name, call.id, call.arguments) as tool_span:
                result = run_tool(call.name, call.arguments, confirm)
                tracing.tool_result(tool_span, result)
            log(f"  [{call.name}] {json.dumps(call.arguments)[:110]} -> {json.dumps(result)[:110]}")
            results.append((call.id, result))
        reply = model.send_results(results, reply.id)


def chat():
    # This is chat.py from Week 2, but with the tools. You type a message and read the reply, and an empty
    # line ends the chat.
    if not config.API_KEY:  # check the key first, like the app.py from class
        print("No API key found. Copy .env.example to .env and fill in ANTHROPIC_API_KEY.")
        return
    tracing.setup()  # creates the Langfuse client, only once
    model = ClaudeModel(tools.DECLARATIONS)  # the same one for the whole session, it keeps the conversations
    previous = None
    while message := input("you > ").strip():
        try:
            previous, answer = ask(model, message, previous)
        except Exception as error:  # the conversation continues from the last reply we got
            print(explain(error))
            continue
        if answer:
            print("ai  >", answer)


if __name__ == "__main__":
    # To test it (needs ANTHROPIC_API_KEY in .env and the data in data/):  uv run python -m
    # padelbuddy.agent
    chat()
