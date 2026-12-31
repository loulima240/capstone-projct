"""
Points page, where a person sees the points they won and exchanges them for prizes, which are looks for the
card in Profile and offers that are only examples for now. Each person only sees their own. Someone without
an account sees how it works. points.py has the rules and web/points.js draws the page.
"""
import streamlit as st

from padelbuddy import points
from web import draw, visitor

account = visitor.account()
draw.full_window()
result = draw.draw("points", {**points.page_data(account), "me": account and account["player"],
                              "problem": st.session_state.pop("points_problem", None)}, key="points")

if (action := result.act) and account:
    if action["do"] == "choose":
        st.session_state.points_problem = points.choose(account, action["prize"])
    elif action["do"] == "wear":
        st.session_state.points_problem = points.wear(account, action["look"])
    st.rerun()
