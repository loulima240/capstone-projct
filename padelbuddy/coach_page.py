"""
What the Coach page does with a message, a click on Yes or No, or a goal to delete. The conversation is
one dictionary, kept by the page in st.session_state, because every click runs the page again.
A page cannot wait at input(): the question of a delete is kept, and the click runs the tool again
with the user's answer, without asking the model (Week 6).
"""
import json
import uuid

from padelbuddy import agent, config, llm, names, player_summary, tools, tracing

# AI Act, art. 50: shown wherever a person can talk to the agent.
AI_NOTICE = ("You are talking to an AI assistant. "
             "Its analysis is based on the match data and may contain mistakes.")


# What the page says after a click: with yes, with no.
AFTER = {"delete_goal": ("The goal was deleted.", "The goal was kept."),
         "delete_results": ("The results were deleted.", "The results were kept.")}


def new_chat(model):
    return {
        "model": model,  # kept: it holds the conversations
        "id": uuid.uuid4().hex,  # one session per tab in the traces
        "me": None,  # the player the user was in the last message
        "owner": None,  # the player of the account that is signed in: the page sets it on every run
        "previous_id": None,
        "messages": [],  # each with the tool lines it caused, the charts and "out": why it shows the cartoon
        "questions": {},  # question: (tool, arguments), for each question waiting for a click
        "answers": [],  # the clicks' results, sent in front of the next message
        "waiting": None,  # a message the user sent and the coach has not answered yet
    }


def take(chat, text):
    """A message of the user: the coach answers it next, unless it is too long to send to the AI."""
    if len(text) > config.MAX_TEXT:
        chat["messages"].append({"role": "assistant", "tools": [], "out": "long", "content":
                                 f"Your message is too long: at most {config.MAX_TEXT} letters. "
                                 "It was not sent to the AI."})
        return
    chat["messages"].append({"role": "user", "content": text, "tools": []})
    chat["waiting"] = text


def ask_later(chat, name, arguments):
    def keep(question):  # keep the question for the buttons, answer "not yet"
        chat["questions"][question] = (name, arguments)
        return None
    return keep


def chart(name, arguments, result):
    """What one tool returned, as bars: a title and [label, value, highlighted]. None for the other tools."""
    if "error" in result:
        return None
    if name == "player_shots":
        rows = [s for s in result["shots"]
                if s["shots"] >= player_summary.MIN_SHOTS and s["error_vs_average"] is not None]
        _, weak = player_summary.strong_and_weak(result["shots"])
        weakest = weak[0]["shot_type"] if weak else None
        title = "shots that end in an error"
        bars = [[s["shot_type"].replace("_", " "), s["error_pct"], s["shot_type"] == weakest] for s in rows]
    elif name == "player_partners":
        rows = [p for p in result["partners"] if p["games"] >= player_summary.MIN_GAMES][:5]
        best = player_summary.best_partner(result["partners"])
        title = "points won with each partner"
        bars = [[names.name(p["partner"]), p["won_points_pct"], p is best] for p in rows]
    elif name == "player_opponents":
        rows = [o for o in result["opponents"] if o["games"] >= player_summary.MIN_GAMES]
        rows.sort(key=lambda o: -o["won_points_pct"])
        rows = rows if len(rows) <= 6 else rows[:3] + rows[-3:]  # the three best and the three worst
        title = "points won against each opponent"
        bars = [[names.name(o["opponent"]), o["won_points_pct"], o is rows[0]] for o in rows]
    elif name == "player_movement":
        title = "time in each part of the court"
        places = {"net": "at the net", "transition": "in between", "back": "at the back"}
        bars = [[label, result["time_share_pct"][zone], False] for zone, label in places.items()]
    else:
        return None
    player = names.name(names.code(arguments["player"]))
    return {"title": f"{player}, {title}", "bars": bars} if bars else None


def send(chat, prompt, me=None):
    """One message to the agent. The reply, or what went wrong, is added to the messages.
    me: the player the user chose in Profile, so that the coach knows who "I" is."""
    if me:
        who = [f"I am {names.name(me)}."]
    elif chat["me"]:  # they took the choice back: the earlier messages still say it
        who = [f"I am not {names.name(chat['me'])} any more."]
    else:
        who = []
    chat["me"] = me
    chat["questions"].clear()  # a new message drops the open questions: no old button acts
    log, charts, out = [], [], None

    def run_tool(name, arguments, _confirm):  # what ask() calls: the page's confirm, not input()
        nonlocal out
        result = tools.run_tool(name, arguments, ask_later(chat, name, arguments), chat["owner"])
        if name == "report_order":  # the page draws the warning above the answer
            out = "order"
        if bars := chart(name, arguments, result):
            charts.append(bars)
        return result

    try:
        chat["previous_id"], reply = agent.ask(
            chat["model"], "\n".join([*who, *chat["answers"], prompt]), chat["previous_id"],
            log=lambda line: log.append(line.strip()), run_tool=run_tool, conversation_id=chat["id"])
        chat["answers"].clear()  # only now: after a failed request, the retry sends them
    except Exception as error:  # the page stays up and says what went wrong
        reply = llm.explain(error)
    reply = reply or "No answer this time: the tool calls below are what was done."
    chat["messages"].append({"role": "assistant", "content": reply, "tools": log, "charts": charts[-2:],
                             "out": out})


def ask_to_delete(chat, goal_id):
    """The Delete next to a goal: the same tool as the agent's, so the same question."""
    arguments = {"id": goal_id}
    tools.run_tool("delete_goal", arguments, ask_later(chat, "delete_goal", arguments))


def answer(chat, question, yes):
    """A click: the code runs the tool again with the user's answer. The model is not asked."""
    if (call := chat["questions"].pop(question, None)) is None:  # a second click
        return
    name, arguments = call
    said = "Yes" if yes else "No"
    # The question is built again from what is saved: if that changed, it differs, so no delete.
    with tracing.agent_turn(said, chat["id"]) as root:  # the click is a turn of its own
        with tracing.tool_call(name, "click", arguments) as span:
            result = tools.run_tool(name, arguments, lambda q: yes and q == question, chat["owner"])
            tracing.tool_result(span, result)
        tracing.end_turn(root, "answer", 0, said)
    deleted, kept = AFTER[name]
    text = deleted if result.get("deleted") else result.get("error") or kept
    chat["messages"].append({"role": "assistant", "content": text, "tools": []})
    chat["answers"].append(f"Answered {said} to: {question} Result: {json.dumps(result)}")  # for the model
