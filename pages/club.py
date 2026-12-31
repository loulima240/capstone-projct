"""
Club page, with the open games, when each player is free, who to play with and the chat. Everybody can
look, but to write you have to sign in, and what you write always has the name of your account's player.
club_page.py has the rules and the records, and web/club.js draws them. The page asks for news every few
seconds (the trigger `news`), and each time this file runs again from the start, like with any click.
"""
import streamlit as st

from padelbuddy import club_page, points
from web import draw, visitor

account = visitor.account()
me = account["player"] if account else None  # we don't use the player chosen in Profile without an account
if "club_open" not in st.session_state:  # once per browser tab, because the games take a while the first time
    try:
        with draw.loading("Opening the club..."):
            club_page.seasons()
    except Exception:  # no file or no database
        st.title("Club")
        draw.no_games()
        st.stop()
    st.session_state.club_open = True
draw.full_window()
result = draw.draw("club", {**club_page.page_data(me), "problem": st.session_state.get("club_problem")},
                   key="club")

if (action := result.act) and me:
    before = points.balance(me)
    st.session_state.club_problem = club_page.act(me, action)
    visitor.won(points.balance(me) - before)
    st.rerun()
