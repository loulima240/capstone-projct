"""
Agree page, which asks a person to accept the terms before they enter. It is for who comes from Google for
the first time, and for who has an account from before these terms. The form to create an account with an
email has its own box (web/account.js). Who says no is signed out, and can still look around like any visitor.
"""
import streamlit as st

from padelbuddy import config
from web import draw, visitor

st.session_state.welcomed = True  # they came from Welcome, or have been here before
waiting = st.session_state.get("waiting")
if not waiting:  # already answered, or somebody opened this address by hand
    if not st.session_state.get("account"):
        st.switch_page("pages/home.py")
    # Welcome sends each person to the page where they were
    st.switch_page("pages/friend.py" if st.session_state.get("friend_code") else "pages/welcome.py")

draw.full_window()
result = draw.draw("agree", {"known": "player" in waiting, "contact": config.CONTACT}, key="agree")

if action := result.act:
    if action.get("agree") == "yes":
        visitor.agree()
    else:
        visitor.leave()
    st.rerun()
