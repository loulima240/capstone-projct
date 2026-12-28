"""
Club: open games, when each player is free, who to play with and the chat.
club_page.py keeps the rules and the records, web/club.js draws them.
"""
import streamlit as st

from padelbuddy import club_page, tools
from web import draw

with draw.loading("Opening the club..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)
if "error" in listed:
    st.title("Club")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()
players = [row["player"] for row in listed["players"]]
draw.full_window()


@st.fragment(run_every=5)  # what the others write appears without reloading the page
def club():
    me = st.session_state.get("me")
    members = sorted({*players, *listed["new_players"], *club_page.members()})
    result = draw.draw("club", {**club_page.page_data(me), "names": members,
                                "problem": st.session_state.get("club_problem")}, key="club")
    if not (action := result.act):
        return
    problem = None
    if action["do"] == "enter":  # the player says who they are, as in Profile
        me, problem = (club_page.join(action["name"], members) if action.get("new")
                       else (action["name"] if action["name"] in members else None, None))
        if me:
            draw.become(me, recorded=me in players)
    elif me:
        problem = club_page.act(me, action)
    st.session_state.club_problem = problem
    st.rerun(scope="fragment")


club()
