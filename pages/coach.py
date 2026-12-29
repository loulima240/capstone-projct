"""
Coach page, with the same agent as the terminal (python -m padelbuddy.agent) but in a chat.
coach_page.py talks to the agent, and web/coach.js draws the conversation and the goals.
"""
import streamlit as st

from web import draw, visitor

with draw.loading("Calling the coach..."):  # the first time, the libraries of the agent take a while
    from padelbuddy import coach_page, config, llm, names, store, tools, tracing


if not config.API_KEY:
    st.title("Coach")
    st.caption(coach_page.AI_NOTICE)
    st.error("No API key: set ANTHROPIC_API_KEY in .env, or in the app's secrets when it is online.")
    st.stop()
tracing.setup()  # runs every time, but the Langfuse client is always the same one

if "chat" not in st.session_state:  # once per browser tab
    st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
chat = st.session_state.chat
account = visitor.account()
chat["owner"] = account["player"] if account else None  # not the player chosen in Profile without an account
me = st.session_state.get("me")  # the player the user chose in Profile
newcomer = bool(me) and me not in names.NAMES
# The first questions are about the user, or about another player if the user has no recorded games.
who = names.name(me if me in names.NAMES else st.session_state.get("players_name") or "P01")
hints = [f"What should {who} practise?", f"Who does {who} play best with?", f"Who should {who} play against?",
         f"Did {who} improve during the season?", f"How does {who} move on court?"]
if newcomer:
    hints = ["Save a goal for me: fewer errors at the net", *hints[:3]]

draw.full_window()
result = draw.draw("coach", {
    "me": me,
    "goals": [goal for goal in store.make_goals().all_goals() if me in (None, goal["player"])],
    "messages": chat["messages"],
    "questions": list(chat["questions"]),
    "busy": chat["waiting"] is not None,
    "hints": hints, "newcomer": newcomer,
    "notice": coach_page.AI_NOTICE,
    # The cartoon for a message that is too long or gives orders to the AI. We only send it when it is
    # needed.
    "cartoon": draw.cartoon() if any(message.get("out") for message in chat["messages"]) else "",
}, key="coach")

if action := result.act:
    if action["do"] == "ask" and chat["waiting"] is None:
        coach_page.take(chat, action["text"])
    elif action["do"] == "new":  # a new id and an empty list, but the saved goals stay
        st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
    elif action["do"] == "delete":
        coach_page.ask_to_delete(chat, int(action["id"]))
    elif action["do"] == "answer":
        coach_page.answer(chat, action["question"], action["yes"])
    st.rerun()

if chat["waiting"] is not None:  # the message is already on the screen, so now the agent answers it
    prompt, chat["waiting"] = chat["waiting"], None  # we clear it first, so it is not sent twice
    coach_page.send(chat, prompt, me)
    st.rerun()
