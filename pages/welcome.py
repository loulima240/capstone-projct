"""
Welcome: the first page of who has no account, with the form to create one or sign in.
accounts.py checks what was written, web/welcome.js draws the page. It reads no games, so it opens at once.
"""
import streamlit as st

from padelbuddy import accounts
from web import draw, visitor

st.session_state.welcomed = True  # from now on, Home opens as usual
came_from = st.session_state.get("came_from")
if account := st.session_state.get("account"):
    # back to where they were, except a new account, which has the first steps to do, or when Home has
    # something to ask them
    back = (came_from in ("club", "coach", "results") and not account.get("new")
            and not accounts.looks_like(account))
    draw.go(came_from if back else "home", "welcome")

draw.full_window()
result = draw.draw("welcome", {"google": visitor.google_ready(),
                               "problem": st.session_state.pop("welcome_problem", None)}, key="welcome")

if action := result.act:
    st.session_state.welcome_problem = visitor.join(action)
    st.rerun()
