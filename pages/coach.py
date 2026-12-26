"""
Coach: the same agent as the terminal (python -m padelbuddy.agent), in a chat page.
Follows the Week 6 app.py:
- everything the chat needs lives in st.session_state, because every message runs this file again;
- a page cannot wait at input(): a delete is asked with Yes/No buttons, and the click runs the
  tool again with the user's answer, without asking the model.
"""
import json
import uuid

import streamlit as st

from padelbuddy import agent, config, tools, tracing
from padelbuddy.llm import ClaudeModel

# AI Act, art. 50: shown wherever a person can talk to the agent.
AI_NOTICE = (
    "You are talking to an AI assistant. "
    "Its analysis is based on the match data and may contain mistakes."
)

st.title("Coach")
st.caption(AI_NOTICE)
if not config.API_KEY:
    st.error("No API key: set ANTHROPIC_API_KEY in .env, or in the app's secrets when it is online.")
    st.stop()
tracing.setup()  # on every run: the same one Langfuse client for the whole process

if "chat" not in st.session_state:  # once per browser tab
    st.session_state.chat = {
        "model": ClaudeModel(tools.DECLARATIONS),  # kept: it holds the conversations
        "id": uuid.uuid4().hex,  # one session per tab in the traces
        "previous_id": None,
        "messages": [],  # each with the tool lines it caused
        "questions": {},  # question: (tool, arguments), for each question waiting for a click
        "answers": [],  # the clicks' results, sent in front of the next message
    }
chat = st.session_state.chat


def confirm(name, arguments):
    def keep(question):  # a page cannot wait for a click: keep the question, answer "not yet"
        chat["questions"][question] = (name, arguments)
        return None
    return keep


def answer(question, yes):
    """A click: the code runs the tool again with the user's answer. The model is not asked."""
    if (call := chat["questions"].pop(question, None)) is None:  # a second click
        return
    name, arguments = call
    said = "Yes" if yes else "No"
    # The question is built again from the goal: if the goal changed, it differs, so no delete.
    with tracing.agent_turn(said, chat["id"]) as root:  # the click is a turn of its own
        with tracing.tool_call(name, "click", arguments) as span:
            result = tools.run_tool(name, arguments, lambda q: yes and q == question)
            tracing.tool_result(span, result)
        tracing.end_turn(root, "answer", 0, said)
    line = f"Answered {said} to: {question} Result: {json.dumps(result)}"
    chat["messages"].append({"role": "assistant", "content": line, "tools": []})
    chat["answers"].append(line)


for message in chat["messages"]:
    with st.chat_message(message["role"]):
        if message["tools"]:
            with st.expander(f"Tool calls: {len(message['tools'])}"):
                for line in message["tools"]:
                    st.text(line)
        st.markdown(message["content"])

# disable: no second message while one is being answered.
if prompt := st.chat_input("Ask about a player, a pair or a goal", submit_mode="disable"):
    chat["questions"].clear()  # a new message drops the open questions: no old button acts
    chat["messages"].append({"role": "user", "content": prompt, "tools": []})
    with st.chat_message("user"):
        st.markdown(prompt)
    log = []

    def run_tool(name, arguments, _confirm):  # what ask() calls: the page's confirm, not input()
        return tools.run_tool(name, arguments, confirm(name, arguments))

    with st.chat_message("assistant"):
        with st.status("Working...") as status:
            def write(line):
                log.append(line.strip())
                status.text(line.strip())

            try:
                chat["previous_id"], reply = agent.ask(
                    chat["model"], "\n".join([*chat["answers"], prompt]), chat["previous_id"],
                    log=write, run_tool=run_tool, conversation_id=chat["id"])
                chat["answers"].clear()  # only now: after a failed request, the retry sends them
            except Exception as error:  # the page stays up and says what went wrong
                reply = f"Something went wrong ({type(error).__name__}). Try again in a moment."
            status.update(label=f"Tool calls: {len(log)}", state="complete", expanded=False)
        reply = reply or "No answer this time: the tool calls above are what was done."
        st.markdown(reply)
    chat["messages"].append({"role": "assistant", "content": reply, "tools": log})

# After the message: the questions this turn left, outside the messages so a click reaches them.
for i, question in enumerate(chat["questions"]):
    st.warning(question)
    yes, no = st.columns(2)
    yes.button("Yes", key=f"yes{i}", on_click=answer, args=(question, True))
    no.button("No", key=f"no{i}", on_click=answer, args=(question, False))
