"""
Friend: what a person sees when they open the link of a friend. Who has no account creates one here, or signs
in, and the two are friends. friends.py keeps the rules, web/friend.js draws the page.
"""
import streamlit as st

from padelbuddy import friends
from web import draw, visitor

st.session_state.welcomed = True  # this is their first page: Home does not send them to Welcome
code = st.query_params.get("code") or st.session_state.get("friend_code")
account = visitor.account()
me, host = account["player"] if account else None, friends.host(code)

if me and st.session_state.pop("friend_yes", False):  # they said yes, and had to sign in first
    friends.accept(code, me)
state = "old" if host is None else "own" if host == me else "ask"
if me and host in friends.of(me):
    state = "friends"

draw.full_window()
result = draw.draw("friend", {"host": host, "me": me, "code": code, "state": state,
                              "google": visitor.google_ready(),
                              "problem": st.session_state.pop("friend_problem", None)}, key="friend")

if action := result.act:
    if action["do"] == "yes":
        st.session_state.friend_yes = True
    else:
        st.session_state.friend_problem = visitor.join(action)
        st.session_state.friend_yes = st.session_state.friend_problem is None
    st.rerun()
