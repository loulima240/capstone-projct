"""
Club: open games, when each player is free, who to play with and the chat.
club_page.py keeps the rules and the records, web/club.js draws them. The page asks for news every few
seconds (the trigger `news`), and each time this file runs again from the start, as with any click.
"""
import streamlit as st

from padelbuddy import club_page, tools
from web import draw

if "club_players" not in st.session_state:  # once per browser tab: the players do not change
    with draw.loading("Opening the club..."):
        listed = tools.run_tool("list_players", {}, confirm=None)
    if "error" in listed:
        st.title("Club")
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")
        st.stop()
    st.session_state.club_players = [row["player"] for row in listed["players"]]
    st.session_state.club_new = listed["new_players"]  # who has only results from photos

players, me = st.session_state.club_players, st.session_state.get("me")
members = sorted({*players, *st.session_state.club_new, *club_page.members()})
draw.full_window()
result = draw.draw("club", {**club_page.page_data(me), "names": members,
                            "problem": st.session_state.get("club_problem")}, key="club")

if action := result.act:
    problem = None
    if action["do"] == "enter":  # the player says who they are, as in Profile
        if action.get("new"):
            me, problem = club_page.join(action["name"], members)
        else:
            me = action["name"] if action["name"] in members else None
        if me:
            draw.become(me, recorded=me in players)
    elif me:
        problem = club_page.act(me, action)
    st.session_state.club_problem = problem
    st.rerun()
