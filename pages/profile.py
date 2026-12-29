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
    draw.no_games()
    st.stop()

players, account = [row["player"] for row in listed["players"]], visitor.account()
if account:
    names = [account["name"], *accounts.free_players(players)]
else:  # and who has only results from photos, or entered in the Club page
    names = players + sorted({*listed["new_players"], *club_page.members()})
me = st.session_state.get("me")
draw.full_window()
profile = profile_page.page_data(me, recorded=me in players) if account or me in names else None
result = draw.draw("profile", {"names": names, "me": profile, "email": account and account["email"],
                               "password": bool(account and account["password"]),
                               "asking": st.session_state.get("profile_asking"),
                               "note": st.session_state.pop("profile_note", None),
                               "problem": st.session_state.pop("profile_problem", None)}, key="profile")

if action := result.act:
    # what is open under the email: "delete" asks first, because it cannot be undone; "password" is a form
    st.session_state.profile_asking = action.get("ask")
    if action.get("leave"):
        visitor.leave()
    elif action.get("really") and account:
        accounts.delete(account)
        visitor.leave()
    elif "password" in action and account:
        try:
            account = accounts.change_password(account, action)
            visitor.enter(account, accounts.new_session(account["email"]))  # this browser stays signed in
            st.session_state.profile_note = "Your password was saved. Any other browser has to sign in again."
        except accounts.Problem as problem:
            st.session_state.update(profile_problem=str(problem), profile_asking="password")
    elif "me" in action and account:
        try:
            visitor.enter(accounts.play_as(account, action["me"]))
        except accounts.Problem as problem:
            st.session_state.profile_problem = str(problem)
    elif "me" in action:
        me = action["me"] if action["me"] in names else None
        visitor.become(me, recorded=me in players)
    st.rerun()
