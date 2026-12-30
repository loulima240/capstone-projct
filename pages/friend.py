"""
Friend page, which opens with a friend's link. Someone without an account creates one here, or signs in, and
then the two are friends. A new account goes from here to the first steps (start.py). friends.py has the
rules and web/friend.js draws the page.
"""
import streamlit as st

from padelbuddy import friends
from web import draw, visitor

st.session_state.welcomed = True  # this is their first page, so Home doesn't send them to Welcome
code = st.query_params.get("code") or st.session_state.get("friend_code")
st.session_state.friend_code = code  # agree.py comes back here, and the address loses the code on the way
account = visitor.account()
me, host = account["player"] if account else None, friends.host(code)
new = bool(account and st.session_state.account.get("new"))  # they still have the first steps to do

if me and st.session_state.pop("friend_yes", False):  # they said yes, and had to sign in first
    friends.accept(code, me)
state = "old" if host is None else "own" if host == me else "ask"
if me and host in friends.of(me):
    state = "friends"

draw.full_window()
result = draw.draw("friend", {"host": host, "me": me, "code": code, "state": state, "new": new,
                              "google": visitor.google_ready(),
                              "problem": st.session_state.pop("friend_problem", None)}, key="friend")

if action := result.act:
    if action["do"] == "yes":
        st.session_state.friend_yes = True
    else:
        st.session_state.friend_problem = visitor.join(action)
        st.session_state.friend_yes = st.session_state.friend_problem is None
    st.rerun()
