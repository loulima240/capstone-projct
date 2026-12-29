"""
Coach: the same agent as the terminal (python -m padelbuddy.agent), in a chat page.
coach_page.py talks to the agent, web/coach.js draws the conversation and the goals.
"""
import base64

import streamlit as st

from web import draw, visitor

with draw.loading("Calling the coach..."):  # the first time, the libraries of the agent take a while
    from padelbuddy import coach_page, config, llm, names, store, tools, tracing


def cartoon():
    """web/blame.webp as an address that the page can show, like the pictures of About."""
    return "data:image/webp;base64," + base64.b64encode((draw.WEB / "blame.webp").read_bytes()).decode()


if not config.API_KEY:
    st.title("Coach")
    st.caption(coach_page.AI_NOTICE)
    st.error("No API key: set ANTHROPIC_API_KEY in .env, or in the app's secrets when it is online.")
    st.stop()
tracing.setup()  # on every run: the same one Langfuse client for the whole process

if "chat" not in st.session_state:  # once per browser tab
    st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
chat = st.session_state.chat
account = visitor.account()
chat["owner"] = account["player"] if account else None  # not the player chosen in Profile without an account
me = st.session_state.get("me")  # the player the user chose in Profile
newcomer = bool(me) and me not in names.NAMES
# the first questions are about the user, or about another player if the user has no recorded games
who = names.name(me if me in names.NAMES else st.session_state.get("players_name") or "P01")
hints = [f"What should {who} practise?", f"Who does {who} play best with?", f"Who should {who} play against?",
         f"Did {who} improve during the season?", f"How does {who} move on court?"]
if newcomer:
    hints = [*hints[:3], "Save a goal for me: fewer errors at the net"]

draw.full_window()
result = draw.draw("coach", {
    "me": me,
    "goals": [goal for goal in store.make_store().all_goals() if me in (None, goal["player"])],
    "messages": chat["messages"],
    "questions": list(chat["questions"]),
    "busy": chat["waiting"] is not None,
    "hints": hints, "newcomer": newcomer,
    "notice": coach_page.AI_NOTICE,
    # the cartoon of a message that is too long or gives orders to the AI: sent only when there is one
    "cartoon": cartoon() if any(message.get("out") for message in chat["messages"]) else "",
}, key="coach")

if action := result.act:
    if action["do"] == "ask" and chat["waiting"] is None:
        coach_page.take(chat, action["text"])
    elif action["do"] == "new":  # a new id and an empty list: the saved goals stay
        st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
    elif action["do"] == "delete":
        coach_page.ask_to_delete(chat, int(action["id"]))
    elif action["do"] == "answer":
        coach_page.answer(chat, action["question"], action["yes"])
    st.rerun()

if chat["waiting"] is not None:  # the message is already on the screen: now the agent answers it
    prompt, chat["waiting"] = chat["waiting"], None  # taken first: a second run must not send it again
    coach_page.send(chat, prompt, me)
    st.rerun()
