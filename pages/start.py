"""
Start page, with three short steps for someone who just created an account. They choose their side of the
court, when they usually play and what to open first, and that page opens at the end with its tour (web/tours.js). The choices are saved
in the player's card in Club, where they can be changed. Someone who came with a friend's link may have
filled in that card already, so the steps open with what it says. web/start.js draws the steps.
"""
import streamlit as st

from padelbuddy import club_page, store
from web import draw, visitor

account = visitor.account()
if not account or not st.session_state.account.get("new"):  # the steps are shown only once
    st.switch_page("pages/home.py")

saved = next((person for person in store.make_club().people() if person["player"] == account["player"]), {})
draw.full_window()
result = draw.draw("start", {"me": account["player"], "saved": saved}, key="start")

if action := result.act:
    if action["do"] == "start":
        club_page.act(account["player"], action)
    st.session_state.account = {**account, "new": False}
    page = action.get("page")  # Home opens if they skip the steps, or if they choose none of the four
    st.switch_page(f"pages/{page if page in ('club', 'coach', 'results', 'players') else 'home'}.py")
