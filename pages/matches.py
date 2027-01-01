"""
Matches page, with the result of one match, what separated the two teams and what each player did.
match_page.py calculates the numbers and web/matches.js draws them. Someone without recorded matches first
reads that they have none, and sees the matches of the others only after asking for them.
The AI writes a report of the match when the user asks for it, and match_report.py checks its numbers.
"""
import streamlit as st

from padelbuddy import config, match_page, tools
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
newcomer = bool(me) and me not in names
match = None  # what a newcomer gets until they choose
if st.session_state.get("matches_match") not in codes and not newcomer:
    st.session_state.matches_match = codes[0]  # the newest

# The report of the match on the screen, with "writing" while the AI works, and then "text" or "problem".
report = st.session_state.get("matches_report", {})
if report.get("id") != st.session_state.get("matches_match"):  # it is of another match
    report = {}

draw.full_window()
if st.session_state.get("matches_match") in codes:
    with draw.loading("Reading the shots..."):  # only the first time for each match
        match = match_page.page_data(st.session_state.matches_match)
result = draw.draw("matches", {"names": names, "of": player, "match": match, "list": rows,
                               "newcomer": newcomer, "ai": bool(config.API_KEY), "report": report},
                   key="matches")
if result.only is not None:  # with an empty text we show the matches of all players
    st.session_state.matches_player = result.only or None
    st.session_state.matches_match = match_page.match_rows(result.only or None)[0]["id"]  # their newest
    st.rerun()
if result.act and result.act["do"] == "report" and match and config.API_KEY:
    st.session_state.matches_report = {"id": match["id"], "writing": True}
    st.rerun()

if report.get("writing"):  # the page already says that it is being written, so now the AI writes it
    from padelbuddy import match_report, tracing  # here because the AI library takes a while to load

    report["writing"] = False  # we change this first, so that a second run doesn't pay for it again
    tracing.setup()
    try:
        report["text"] = match_report.write(report["id"])
    except Exception as error:  # the page stays open and shows what went wrong
        report["problem"] = "The report could not be written. " + match_report.explain(error)
    st.rerun()
