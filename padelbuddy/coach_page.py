"""
What the Coach page does with a message, with a click on Yes or No, and with a goal to delete.
The conversation is a dictionary that the page keeps in st.session_state, because every click runs
the page again. With an account, it is also saved with store.py, to be opened another day. A page can't
wait at input(), so we save the question before a delete, and the click runs the tool again with the
user's answer, without asking the model (Week 6).
"""
import json
import uuid

from padelbuddy import accounts, agent, config, llm, names, player_summary, prompts, store, tools, tracing

# The AI Act (art. 50) asks us to show this wherever a person can talk to the agent.
AI_NOTICE = ("You are talking to an AI assistant. "
             "Its analysis is based on the match data and may contain mistakes.")


# What the page says after a click, first for Yes and then for No.
AFTER = {"delete_goal": ("The goal was deleted.", "The goal was kept."),
         "delete_game_plan": ("The game plan was deleted.", "The game plan was kept."),
         "delete_results": ("The results were deleted.", "The results were kept.")}

# A long conversation costs more with each message, because the model reads all of it again (Week 2). When it
# passes config.CHAT_TOKENS, the old messages become a summary, and the last RECENT ones stay as they are.
RECENT = 6


def new_chat(model):
    return {
        "model": model,  # we keep the model because it has the conversations
        "id": uuid.uuid4().hex,  # one session per tab in the traces
        "me": None,  # the player the user was in the last message
        "owner": None,  # the player of the account that is signed in, set by the page on every run
        "goals": None,  # where the goals of this person are, set by the page on every run
        "previous_id": None,
        "messages": [],  # each one has its tool lines, its charts and "out", the reason to show the cartoon
        "questions": {},  # question -> (tool, arguments), the questions that are waiting for a click
        "answers": [],  # the results of the clicks, sent before the next message
        "waiting": None,  # a message that the coach has not answered yet
        "summary": "",  # what the coach keeps of the old messages in a long conversation
        "summed": 0,  # how many messages, from the first one, are in the summary
    }


def save(chat):
    """Saves the conversation in the account of the person. Without an account, nothing is saved."""
    asked = [m["content"] for m in chat["messages"] if m["role"] == "user"]
    if chat["owner"] is None or not asked:
        return
    store.make_chats().save({"id": chat["id"], "player": chat["owner"], "title": asked[0][:80],
                             "at": str(accounts.now()), "me": chat["me"], "messages": chat["messages"],
                             "summary": chat["summary"], "summed": chat["summed"]})


def saved_chats(owner):
    """Returns the id, the title and the day of the person's conversations, newest first."""
    if owner is None:
        return []
    rows = sorted(store.make_chats().titles(owner), key=lambda row: row["at"], reverse=True)
    return [{"id": row["id"], "title": row["title"], "day": row["at"][:10]} for row in rows]


def open_chat(model, chat_id, owner):
    """Returns a saved conversation, ready to continue, or None if this person has no such conversation."""
    row = store.make_chats().get(chat_id, owner)
    if row is None:
        return None
    chat = {**new_chat(model), "id": chat_id, "me": row["me"], "owner": owner, "messages": row["messages"],
            "summary": row["summary"], "summed": row["summed"]}
    remember(chat, chat["messages"][chat["summed"]:])
    return chat


def remember(chat, messages):
    """Gives the model the summary, if there is one, and these messages, to continue from them."""
    turns = [("user", f"<summary>{chat['summary']}</summary>")] if chat["summary"] else []
    while not turns and messages[0]["role"] != "user":  # a click on Yes or No can come before any question
        messages = messages[1:]
    for message in messages:
        text = message["content"]
        turns.append((message["role"], f"<message>{text}</message>" if message["role"] == "user" else text))
    chat["model"].continue_from(chat["id"], turns)
    chat["previous_id"] = chat["id"]


def shorten(chat):
    """When the conversation has too many tokens, asks the model for a summary of the old messages, and
    continues with it and the recent ones. The page still shows all the messages."""
    if chat["model"].sizes.get(chat["previous_id"], 0) <= config.CHAT_TOKENS:
        return
    messages = chat["messages"]
    if messages and messages[-1]["role"] == "user":  # the new message, which send() is going to send
        messages = messages[:-1]
    cut = max(len(messages) - RECENT, 0)
    while cut and messages[cut]["role"] != "user":  # the recent part has to start with the user
        cut -= 1
    # Each summary is one more request, and the next message can't use the cache. So we only make one when
    # there are several messages to put in it.
    if cut - chat["summed"] < RECENT:
        return
    old = "\n".join(f"{m['role']}: {m['content']}" for m in messages[chat["summed"]:cut])
    text = f"<summary>{chat['summary']}</summary>\n<conversation>{old}</conversation>"
    with tracing.agent_turn(text, chat["id"], name="padelbuddy_summary") as turn:
        reply = llm.ClaudeModel(()).send_text(text, None, prompts.summary_instruction())
        done = reply.status == "completed" and bool(reply.text.strip())
        tracing.end_turn(turn, "answer" if done else "no_answer", 0, reply.text)
    if done:  # without a summary, the conversation continues as it was, and the next message tries again
        text = reply.text.replace("<summary>", "").replace("</summary>", "")  # remember() adds the tags
        chat["summary"], chat["summed"] = text.strip(), cut
        remember(chat, messages[cut:])


def hints(me):
    """Returns the questions to choose from in a new conversation. The only name in them is the user's own,
    so a new player, or a visitor who chose no player, gets questions without names."""
    if me in names.NAMES:
        who = names.name(me)
        return [f"What should {who} practise?", f"Who does {who} play best with?",
                f"Who should {who} play against?", f"Did {who} improve during the season?",
                f"How does {who} move on court?"]
    if me:  # has an account, but no recorded games yet
        return ["Save a goal for me: fewer errors at the net", "Who can I play with on Saturday?",
                "Is there an open game I can join?", "What can you help me with?"]
    return ["What can you help me with?", "Which players have the most games?",
            "What do you look at to say what to practise?"]


def take(chat, text):
    """Saves a message from the user. The coach answers it next, unless it is too long to send to the
    AI."""
    if len(text) > config.MAX_TEXT:
        chat["messages"].append({"role": "assistant", "tools": [], "out": "long", "content":
                                 f"Your message is too long: at most {config.MAX_TEXT} letters. "
                                 "It was not sent to the AI."})
        return
    chat["messages"].append({"role": "user", "content": text, "tools": []})
    chat["waiting"] = text


def ask_later(chat, name, arguments):
    def keep(question):  # save the question for the buttons and answer "not yet"
        chat["questions"][question] = (name, arguments)
        return None
    return keep


def chart(name, arguments, result):
    """Turns the result of a tool into bars, with a title and [label, value, highlighted]. Returns None if
    the tool has no chart."""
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
    elif name == "player_style":
        title = "share of each kind of shot"
        bars = [[s["kind"], s["pct"], False] for s in result.get("shots", [])]
    else:
        return None
    player = names.name(names.code(arguments["player"]))
    return {"title": f"{player}, {title}", "bars": bars} if bars else None


def send(chat, prompt, me=None):
    """Sends one message to the agent and adds the reply, or what went wrong, to the messages. me is the
    player that the user chose in Profile, so that the coach knows who "I" is."""
    if me:
        who = [f"I am {names.name(me)}."]
    elif chat["me"]:  # the user removed the choice, but the earlier messages still mention it
        who = [f"I am not {names.name(chat['me'])} any more."]
    else:
        who = []
    chat["me"] = me
    chat["questions"].clear()  # a new message cancels the open questions, so old buttons do nothing
    log, charts, out = [], [], None

    def run_tool(name, arguments, _confirm):  # ask() calls this, and it uses buttons and not input()
        nonlocal out
        result = tools.run_tool(name, arguments, ask_later(chat, name, arguments), chat["owner"],
                                chat["goals"])
        if name == "report_order":  # the page draws the warning above the answer
            out = "order"
        if bars := chart(name, arguments, result):
            charts.append(bars)
        return result

    try:
        shorten(chat)
        chat["previous_id"], reply = agent.ask(
            chat["model"], "\n".join([*who, *chat["answers"], prompt]), chat["previous_id"],
            log=lambda line: log.append(line.strip()), run_tool=run_tool, conversation_id=chat["id"])
        chat["answers"].clear()  # we only clear them here, so that they are sent again if the request fails
    except Exception as error:  # the page stays open and shows what went wrong
        reply = llm.explain(error)
    reply = reply or "No answer this time: the tool calls below are what was done."
    chat["messages"].append({"role": "assistant", "content": reply, "tools": log, "charts": charts[-2:],
                             "out": out})
    save(chat)


def ask_to_delete(chat, row_id, name="delete_goal"):
    """The Delete button next to a goal or a game plan. It uses the same tool as the agent, so the question
    is the same."""
    arguments = {"id": row_id}
    tools.run_tool(name, arguments, ask_later(chat, name, arguments), chat["owner"], chat["goals"])


def answer(chat, question, yes):
    """Handles a click on Yes or No. The code runs the tool again with the user's answer, without the
    model."""
    if (call := chat["questions"].pop(question, None)) is None:  # a second click
        return
    name, arguments = call
    said = "Yes" if yes else "No"
    # The tool builds the question again from the saved data. If the data changed, the question is
    # different and nothing is deleted.
    with tracing.agent_turn(said, chat["id"]) as root:  # the click has its own trace
        with tracing.tool_call(name, "click", arguments) as span:
            result = tools.run_tool(name, arguments, lambda q: yes and q == question, chat["owner"],
                                    chat["goals"])
            tracing.tool_result(span, result)
        tracing.end_turn(root, "answer", 0, said)
    deleted, kept = AFTER[name]
    text = deleted if result.get("deleted") else result.get("error") or kept
    chat["messages"].append({"role": "assistant", "content": text, "tools": []})
    result_text = json.dumps(result, ensure_ascii=False)  # with the accents, for the model
    chat["answers"].append(f"Answered {said} to: {question} Result: {result_text}")
    save(chat)
