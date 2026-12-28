"""
Players: one player's page, drawn by us instead of with Streamlit's own widgets.
player_page.py works out the numbers, web/players.js draws them.
"""
import streamlit as st

from padelbuddy import player_page, tools
from web import draw

with draw.loading("Reading the games..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in listed:
    st.title("Players")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

names = [row["player"] for row in listed["players"]]
chosen = st.session_state.get("players_name")
if chosen not in names:
    chosen = max(listed["players"], key=lambda row: row["games"])["player"]  # the one with most games

draw.full_window()
with draw.loading("Reading the shots..."):  # only the first time for each player
    player = player_page.page_data(chosen)
result = draw.draw("players", {"names": names, "player": player}, key="players")
if result.player and result.player != chosen:
    st.session_state.players_name = result.player
    st.rerun()
if result.match or result.page:
    draw.follow(result, "Players")
