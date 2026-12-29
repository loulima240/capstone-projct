"""
Welcome: the first page of who has no account, with the form to create one or sign in.
accounts.py checks what was written, web/welcome.js draws the page. It reads no games, so it opens at once.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts, mail
from web import draw, visitor

st.session_state.welcomed = True  # from now on, Home opens as usual
came_from = st.session_state.get("came_from")
if st.session_state.get("account"):
    draw.go(came_from if came_from in ("club", "coach", "results") else "home", "welcome")

draw.full_window()
result = draw.draw("welcome", {"google": visitor.google_ready(), "emails": mail.ready(),
                               "sent": st.session_state.pop("welcome_sent", False),
                               "problem": st.session_state.pop("welcome_problem", None)}, key="welcome")

if action := result.act:
    if action["do"] == "google":
        st.login()
        st.stop()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        if action["do"] == "send_code":
            accounts.send_code(fields)
            st.session_state.welcome_sent = True
            st.rerun()
        account = {"sign_up": accounts.sign_up, "sign_in": accounts.sign_in,
                   "use_code": accounts.use_code}[action["do"]](fields)
        token = accounts.new_session(account["email"])
    except accounts.Problem as problem:
        st.session_state.welcome_problem = str(problem)
        st.rerun()
    except PyMongoError:  # no database: the form says it, and the rest of the site can still be tried
        st.session_state.welcome_problem = "The accounts cannot be reached now. Try again in a minute."
        st.rerun()
    visitor.enter(account, token)
    st.rerun()
