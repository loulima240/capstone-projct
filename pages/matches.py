"""
Matches page, with the result of one match, what separated the two teams and what each player did.
match_page.py calculates the numbers and web/matches.js draws them.
"""
import streamlit as st

from padelbuddy import match_page, tools
from web import draw

with draw.loading("Reading the games..."):  # only the first time, because data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads, so nothing to confirm
if "error" in listed:
    st.title("Matches")
    draw.no_games()
    st.stop()

names = [row["player"] for row in listed["players"]]
me = st.session_state.get("me")
player = st.session_state.get("matches_player")  # only this player's matches, or None for everyone's
rows = match_page.match_rows(player)
codes = [row["id"] for row in rows]
if st.session_state.get("matches_match") not in codes:
    st.session_state.matches_match = codes[0]  # the newest

draw.full_window()
with draw.loading("Reading the shots..."):  # only the first time for each match
    match = match_page.page_data(st.session_state.matches_match)
result = draw.draw("matches", {"names": names, "of": player, "match": match, "list": rows,
                               "newcomer": bool(me) and me not in names}, key="matches")
if result.only is not None:  # with an empty text we show the matches of all players
    st.session_state.matches_player = result.only or None
    st.session_state.matches_match = None
    st.rerun()
