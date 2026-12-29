"""
Welcome: the first page of who has no account, with the form to create one or sign in.
accounts.py checks what was written, web/welcome.js draws the page. It reads no games, so it opens at once.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts
from web import draw, visitor

st.session_state.welcomed = True  # from now on, Home opens as usual
came_from = st.session_state.get("came_from")
if account := st.session_state.get("account"):
    # back to where they were, except when Home has something to ask them
    back = came_from in ("club", "coach", "results") and not accounts.looks_like(account)
    draw.go(came_from if back else "home", "welcome")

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
        token = accounts.new_session(account["email"])
    except accounts.Problem as problem:
        st.session_state.welcome_problem = str(problem)
        st.rerun()
    except PyMongoError:  # no database: the form says it, and the rest of the site can still be tried
        st.session_state.welcome_problem = "The accounts cannot be reached now. Try again in a minute."
        st.rerun()
    visitor.enter(account, token)
    st.rerun()
