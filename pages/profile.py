"""
Profile: the user says which player they are, and the other pages open on that player. With an account, the
player is theirs alone; without one, it is only a choice for this visit.
profile_page.py works out the numbers, web/profile.js draws them.
"""
import streamlit as st

from padelbuddy import accounts, club_page, profile_page, tools
from web import draw, visitor

with draw.loading("Reading the games..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in listed:
    st.title("Profile")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

players, account = [row["player"] for row in listed["players"]], st.session_state.get("account")
if account:
    names = [account["name"], *accounts.free_players(players)]
else:  # and who has only results from photos, or entered in the Club page
    names = players + sorted({*listed["new_players"], *club_page.members()})
me = st.session_state.get("me")
draw.full_window()
profile = profile_page.page_data(me, recorded=me in players) if account or me in names else None
result = draw.draw("profile", {"names": names, "me": profile, "email": account and account["email"],
                               "deleting": st.session_state.get("deleting_account", False),
                               "problem": st.session_state.pop("profile_problem", None)}, key="profile")

if action := result.act:
    st.session_state.deleting_account = bool(action.get("delete"))  # deleting cannot be undone: ask first
    if action.get("leave"):
        visitor.leave()
    elif action.get("really") and account:
        accounts.delete(account)
        visitor.leave()
    elif "me" in action and account:
        try:
            visitor.enter(accounts.play_as(account, action["me"]))
        except accounts.Problem as problem:
            st.session_state.profile_problem = str(problem)
    elif "me" in action:
        me = action["me"] if action["me"] in names else None
        visitor.become(me, recorded=me in players)
    st.rerun()
