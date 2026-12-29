"""
Start: three short steps for who has just created an account, before they explore the site. They choose their
side of the court, when they usually play and what to open first, and that page opens at the end.
The choices go to the player's card in Club, where they can be changed. web/start.js draws the steps.
"""
import streamlit as st

from padelbuddy import club_page
from web import draw, visitor

account = visitor.account()
if not account or not st.session_state.account.get("new"):  # the steps are shown only once
    st.switch_page("pages/home.py")

draw.full_window()
result = draw.draw("start", {"me": account["player"]}, key="start")

if action := result.act:
    if action["do"] == "start":
        club_page.act(account["player"], action)
    st.session_state.account = {**account, "new": False}
    page = action.get("page")  # who skips the steps goes to Home
    st.switch_page(f"pages/{page if page in ('club', 'coach', 'results') else 'home'}.py")
