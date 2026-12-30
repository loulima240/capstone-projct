"""
Players page, with everything about one player. We draw it ourselves and don't use Streamlit's widgets.
player_page.py calculates the numbers and web/players.js draws them.
report.py puts the same numbers in a PDF to download. Someone without recorded matches first reads that they
have none, and sees another player only after choosing one.
"""
import base64

import streamlit as st

from padelbuddy import player_page, report, tools
from web import draw

with draw.loading("Reading the games..."):  # only the first time, because data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads, so nothing to confirm
if "error" in listed:
    st.title("Players")
    draw.no_games()
    st.stop()

names = [row["player"] for row in listed["players"]]
chosen, me = st.session_state.get("players_name"), st.session_state.get("me")
newcomer = bool(me) and me not in names
if newcomer and chosen not in names:
    draw.full_window()
    draw.draw("players", {"names": names, "player": None}, key="players")
    st.stop()
if chosen not in names:
    chosen = max(listed["players"], key=lambda row: row["games"])["player"]  # the one with the most games

account = st.session_state.get("account")
mine = bool(account) and account["player"] == chosen  # the link to the coach is only for this player

draw.full_window()
with draw.loading("Reading the shots..."):  # only the first time for each player
    player = player_page.page_data(chosen)
    pdf = base64.b64encode(report.make(chosen)).decode()  # sent as text to the JavaScript
draw.draw("players", {"names": names, "player": player, "report": pdf,
                      "newcomer": newcomer, "mine": mine}, key="players")
