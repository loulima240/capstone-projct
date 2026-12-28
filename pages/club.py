"""
Club: open games, when each player is free, who to play with and the chat. Everybody can look; to write, a
person signs in, and what they write is always in the name of the player of their account.
club_page.py keeps the rules and the records, web/club.js draws them. The page asks for news every few
seconds (the trigger `news`), and each time this file runs again from the start, as with any click.
"""
import streamlit as st

from padelbuddy import club_page
from web import draw

account = st.session_state.get("account")
me = account["player"] if account else None  # never the player chosen in Profile by who has no account
if "club_open" not in st.session_state:  # once per browser tab: the first time, the games take a while
    try:
        with draw.loading("Opening the club..."):
            club_page.seasons()
    except Exception:  # no file or no database
        st.title("Club")
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")
        st.stop()
    st.session_state.club_open = True
draw.full_window()
result = draw.draw("club", {**club_page.page_data(me), "problem": st.session_state.get("club_problem")},
                   key="club")

if (action := result.act) and me:
    st.session_state.club_problem = club_page.act(me, action)
    st.rerun()
