"""
Matches: one match's result, what separated the two teams and what each player did.
match_page.py works out the numbers, web/matches.js draws them.
"""
import streamlit as st

from padelbuddy import match_page, tools
from web import draw

with draw.loading("Reading the games..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in listed:
    st.title("Matches")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

names = [row["player"] for row in listed["players"]]
player = st.session_state.get("matches_player")  # only this player's matches, or None for everyone's
rows = match_page.match_rows(player)
codes = [row["id"] for row in rows]
if st.session_state.get("matches_match") not in codes:
    st.session_state.matches_match = codes[0]  # the newest

draw.full_window()
with draw.loading("Reading the shots..."):  # only the first time for each match
    match = match_page.page_data(st.session_state.matches_match)
result = draw.draw("matches", {"names": names, "of": player, "match": match, "list": rows}, key="matches")
if result.only is not None:  # an empty text: the matches of all players
    st.session_state.matches_player = result.only or None
    st.session_state.matches_match = None
    st.rerun()
if result.match:
    st.session_state.matches_match = result.match
    st.rerun()
draw.follow(result, "Matches")
