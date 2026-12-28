"""
Profile: the user says which player they are, and the other pages open on that player.
profile_page.py works out the numbers, web/profile.js draws them.
"""
import streamlit as st

from padelbuddy import club_page, profile_page, tools
from web import draw

with draw.loading("Reading the games..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in listed:
    st.title("Profile")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

players = [row["player"] for row in listed["players"]]
# and who has only results from photos, or entered in the Club page
names = players + sorted({*listed["new_players"], *club_page.members()})
me = st.session_state.get("me")
draw.full_window()
profile = profile_page.page_data(me, recorded=me in players) if me in names else None
result = draw.draw("profile", {"names": names, "me": profile}, key="profile")

if action := result.act:
    me = action["me"] if action["me"] in names else None
    draw.become(me, recorded=me in players)
    st.rerun()
