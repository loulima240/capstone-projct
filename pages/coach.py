"""
Coach page, with the same agent as the terminal (python -m padelbuddy.agent) but in a chat.
coach_page.py talks to the agent, and web/coach.js draws the conversation, the goals, the
game plans and the saved conversations.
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
owner = account["player"] if account else None  # not the player chosen in Profile without an account
if chat["owner"] not in (None, owner):  # somebody else is here now, and this conversation is not theirs
    st.session_state.chat = chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
chat["owner"], chat["goals"] = owner, visitor.goals()
me = st.session_state.get("me")  # the player the user chose in Profile
newcomer = bool(me) and me not in names.NAMES

draw.full_window()
result = draw.draw("coach", {
    "me": me,
    "goals": [goal for goal in chat["goals"].all_goals() if me in (None, goal["player"])],
    "plans": tools.run_tool("list_game_plans", {}, None, owner).get("plans", []) if owner else [],
    "chats": coach_page.saved_chats(owner), "chat": chat["id"], "signed_in": owner is not None,
    "messages": chat["messages"],
    "summed": chat["summed"],  # the page draws a line after the messages that became a summary
    "questions": list(chat["questions"]),
    "busy": chat["waiting"] is not None,
    "hints": coach_page.hints(me), "newcomer": newcomer,
    "notice": coach_page.AI_NOTICE,
    # The cartoon for a message that is too long or gives orders to the AI. We only send it when it is
    # needed.
    "cartoon": draw.cartoon() if any(message.get("out") for message in chat["messages"]) else "",
}, key="coach")

if action := result.act:
    if action["do"] == "ask" and chat["waiting"] is None:
        coach_page.take(chat, action["text"])
    elif action["do"] == "new":  # a new id and an empty list. What was saved stays
        st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
    elif action["do"] == "delete":
        coach_page.ask_to_delete(chat, int(action["id"]))
    elif action["do"] == "delete_plan":
        coach_page.ask_to_delete(chat, int(action["id"]), "delete_game_plan")
    elif action["do"] == "open" and chat["waiting"] is None:
        model = llm.ClaudeModel(tools.DECLARATIONS)
        st.session_state.chat = coach_page.open_chat(model, str(action["id"]), owner) or chat
    elif action["do"] == "forget" and owner and chat["waiting"] is None:  # the page already asked
        store.make_chats().delete(str(action["id"]), owner)
        if action["id"] == chat["id"]:
            st.session_state.chat = coach_page.new_chat(llm.ClaudeModel(tools.DECLARATIONS))
    elif action["do"] == "answer":
        coach_page.answer(chat, action["question"], action["yes"])
    st.rerun()

if chat["waiting"] is not None:  # the message is already on the screen, so now the agent answers it
    prompt, chat["waiting"] = chat["waiting"], None  # we clear it first, so it is not sent twice
    coach_page.send(chat, prompt, me)
    st.rerun()
