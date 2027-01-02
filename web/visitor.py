"""
Who is visiting, if they are signed in and which player they are. The rules are in accounts.py. This file
saves the answer in st.session_state for the pages: `account` (None if nobody signed in), `me` (the player
that the pages open on) and `token` (what the browser has to keep, or empty if it has to forget it).
Someone who still has to accept the terms is in `waiting`, and not in `account`. Until they accept, they are
like a visitor without an account, and app.py opens the page that asks them (pages/agree.py).
"""
import datetime

import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts, friends, names, points, store

NEWS = datetime.timedelta(seconds=45)  # we save that a person is here at most once in this time


def google_ready():
    """Checks if the app's secrets have the [auth] part that st.login() needs."""
    try:
        return "auth" in st.secrets
    except FileNotFoundError:
        return False


def arrive():
    """Runs every time the app runs. It signs in the people who come back from Google's page."""
    known = st.user.get("is_logged_in") and st.user.get("email_verified")
    if not known or st.session_state.get("account") or st.session_state.get("waiting"):
        return
    if accounts.exists(st.user.email):
        enter(accounts.with_google(st.user.email, st.user.get("name")))
    else:  # we only create the account after they accept the terms
        st.session_state.waiting = {"email": st.user.email, "name": st.user.get("name")}


def for_the_page():
    # someone in `waiting` counts as an account here, so that the browser doesn't send its token again
    known = st.session_state.get("account") or st.session_state.get("waiting")
    account = st.session_state.get("account")
    # `tour` is what a tour gives, and it is None for who can't have points. The browser uses `who` to keep
    # what each account has seen apart. It is a code, so that the email doesn't stay there after signing out.
    return {"account": bool(known), "token": st.session_state.get("token"),
            "tour": points.TOUR if account else None,
            "who": accounts.token_hash(account["email"])[:12] if account else None,
            "toured": st.session_state.get("toured", []) if account else [],
            "won": st.session_state.pop("won", None)}


def back(key):
    """Signs in a browser that gives back its token from an earlier visit."""
    result = st.session_state.get(key)
    if result is None or not result.back or st.session_state.get("account"):
        return
    try:
        account = accounts.back(result.back)
    except PyMongoError:  # the browser keeps its token, so it works when the database is back
        return
    if account:
        enter(account, result.back)
    else:
        st.session_state.token = ""  # too old, or signed out


def toured(key):
    """Gives the points of the tours that the person saw in this browser."""
    result = st.session_state.get(key)
    if result is None or not result.toured:
        return
    try:
        if known := account():
            before = points.rows(known["player"])
            points.saw_tours(known["player"], str(result.toured).split())
            st.session_state.toured = points.tours_seen(known["player"])
            won(known["player"], before)
    except PyMongoError:  # seeing the tour again gives the points
        return


def won(player, before):
    """The next page that opens shows a small window with the points that the person won, or gave back.
    `before` has their rows from before that."""
    if news := points.news(player, before):
        st.session_state.won = {**news, "at": str(accounts.now())}


def enter(account, token=None):
    if token:
        st.session_state.token = token
    if not accounts.has_agreed(account):
        st.session_state.waiting = account
        return
    st.session_state.toured = points.tours_seen(account["player"])  # so that the pages don't read it again
    st.session_state.account, st.session_state.waiting = account, None
    become(account["player"], recorded=account["player"] in names.NAMES)


def agree():
    """The person in `waiting` accepted the terms, so now they enter. Someone new, from Google, gets their
    account here."""
    person = st.session_state.waiting
    try:
        known = "player" in person
        enter(accounts.agree(person) if known else accounts.with_google(person["email"], person["name"]))
    except accounts.Problem:  # the account was deleted in another tab
        leave()


def account():
    """Returns the account as it is now, for the pages that write. In another tab or computer it may have
    been deleted, taken back with Google by the owner of the email, or become a recorded player."""
    known = st.session_state.get("account")
    if known is None:
        return None
    now = store.make_accounts().by_email(known["email"])
    if now is None or now["password"] != known["password"]:
        leave()
        return None
    if now["player"] != known["player"]:
        enter(now)
    if news_due():
        friends.here(now["player"])
        st.session_state.here_at = accounts.now()
    return now


def here():
    """Runs every time the app runs, so that friends see who is online, even on pages that don't call
    account()."""
    if st.session_state.get("account") and news_due():
        account()


def news_due():
    last = st.session_state.get("here_at")
    return last is None or accounts.now() - last >= NEWS


def join(action):
    """Handles the form of account.js, to sign up, sign in or go to Google. Returns a message for the page
    if something is wrong, or None when the person is signed in, or only has to accept the terms."""
    if action["do"] == "google":
        st.login()
        st.stop()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        known = accounts.sign_up(fields) if action["do"] == "sign_up" else accounts.sign_in(fields)
        token = accounts.new_session(known["email"])
    except accounts.Problem as problem:
        return str(problem)
    except PyMongoError:  # the form shows the error, and the rest of the site can still be used
        return "The accounts cannot be reached now. Try again in a minute."
    enter(known, token)
    return None


def goals():
    """Returns the goals this person can read and change, which are their own. Without an account, they are
    the ones of this visit."""
    if known := st.session_state.get("account"):
        return store.OwnGoals(known["player"])
    if st.session_state.get("visit_goals") is None:
        st.session_state.visit_goals = store.VisitGoals()
    return st.session_state.visit_goals


def leave():
    if known := st.session_state.get("account"):
        store.make_friends().forget(known["player"])
        st.session_state.here_at = None
    if token := st.session_state.get("token"):
        accounts.sign_out(token)
    st.session_state.account, st.session_state.waiting, st.session_state.token = None, None, ""
    st.session_state.visit_goals = None
    become(None, recorded=False)
    if st.user.get("is_logged_in"):
        st.logout()


def become(me, recorded):
    """Changes which player the user is (None for nobody), and the other pages open on that player. With
    recorded=False it is a new player, without games to show, so Players and Matches forget what was open."""
    st.session_state.me = me
    st.session_state.matches_match = None
    st.session_state.matches_player = me if recorded else None
    st.session_state.players_name = me if recorded else None
    if "results" in st.session_state:
        st.session_state.results["who"] = None  # so that it opens on the user again
