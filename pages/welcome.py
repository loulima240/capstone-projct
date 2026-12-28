"""
Welcome: the first page of who has no account, with the form to create one or sign in.
accounts.py checks what was written, web/welcome.js draws the page. It reads no games, so it opens at once.
"""
import streamlit as st

from padelbuddy import accounts
from web import draw, visitor

st.session_state.welcomed = True  # from now on, Home opens as usual
came_from = st.session_state.get("came_from")
if st.session_state.get("account"):
    draw.go(came_from if came_from in ("club", "coach", "results") else "home", "welcome")

draw.full_window()
result = draw.draw("welcome", {"google": visitor.google_ready(),
                               "problem": st.session_state.pop("welcome_problem", None)}, key="welcome")

if action := result.act:
    if action["do"] == "google":
        st.login()
        st.stop()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        account = accounts.sign_up(fields) if action["do"] == "sign_up" else accounts.sign_in(fields)
    except accounts.Problem as problem:
        st.session_state.welcome_problem = str(problem)
        st.rerun()
    visitor.enter(account, accounts.new_session(account["email"]))
    if action["do"] == "sign_up" and came_from != "club":
        draw.go("profile", "welcome")  # their card, and where to start
    st.rerun()
