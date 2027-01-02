"""
Profile page, where the user says which player they are, and the other pages open on that player. Without an
account it is just a choice for this visit. An account is always the same player, so only someone whose
account has no recorded matches can choose, and only once (play_as in accounts.py). Until then, they can also
change their name.
profile_page.py calculates the numbers and web/profile.js draws them.
"""
import streamlit as st

from padelbuddy import accounts, club_page, points, profile_page, tools
from web import draw, visitor

with draw.loading("Reading the games..."):  # only the first time, because data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads, so nothing to confirm
if "error" in listed:
    st.title("Profile")
    draw.no_games()
    st.stop()

players, account = [row["player"] for row in listed["players"]], visitor.account()
if account:
    names = [] if account["player"] in players else accounts.free_players(players)
else:  # also players with only results from photos, or who joined the Club
    names = players + sorted({*listed["new_players"], *club_page.members()})
me = st.session_state.get("me")
draw.full_window()
profile = None
if account or me in names:
    profile = profile_page.page_data(me, visitor.goals(), recorded=me in players)
result = draw.draw("profile", {"names": names, "me": profile, "email": account and account["email"],
                               "points": points.balance(account["player"]) if account else None,
                               "look": (account or {}).get("look", points.FIRST_LOOK),
                               "deleting": st.session_state.get("deleting_account", False),
                               "problem": st.session_state.pop("profile_problem", None)}, key="profile")

if action := result.act:
    st.session_state.deleting_account = bool(action.get("delete"))  # we ask first, because it can't be undone
    if action.get("leave"):
        visitor.leave()
    elif action.get("really") and account:
        accounts.delete(account)
        visitor.leave()
    elif ("me" in action or "name" in action) and account:
        try:
            visitor.enter(accounts.play_as(account, action["me"]) if "me" in action
                          else accounts.change_name(account, action["name"]))
        except accounts.Problem as problem:
            st.session_state.profile_problem = str(problem)
    elif "me" in action:
        me = action["me"] if action["me"] in names else None
        visitor.become(me, recorded=me in players)
    st.rerun()
