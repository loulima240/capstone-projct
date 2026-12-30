"""
Who is visiting, if they are signed in and which player they are. The rules are in accounts.py. This file
saves the answer in st.session_state for the pages: `account` (None if nobody signed in), `me` (the player
that the pages open on) and `token` (what the browser has to keep, or empty if it has to forget it).
"""
import datetime

import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts, friends, names, store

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
    if known and not st.session_state.get("account"):
        enter(accounts.with_google(st.user.email, st.user.get("name")))


def for_the_page():
    return {"account": bool(st.session_state.get("account")), "token": st.session_state.get("token")}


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


def enter(account, token=None):
    st.session_state.account = account
    if token:
        st.session_state.token = token
    become(account["player"], recorded=account["player"] in names.NAMES)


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
    if something is wrong, or None when the person is signed in."""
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


def leave():
    if known := st.session_state.get("account"):
        store.make_friends().forget(known["player"])
        st.session_state.here_at = None
    if token := st.session_state.get("token"):
        accounts.sign_out(token)
    st.session_state.account, st.session_state.token = None, ""
    become(None, recorded=False)
    if st.user.get("is_logged_in"):
        st.logout()


def become(me, recorded):
    """Changes which player the user is (None for nobody), and the other pages open on that player. With
    recorded=False it is a new player, without games to show."""
    st.session_state.me = me
    st.session_state.matches_player = me if recorded else None
    if recorded:
        st.session_state.players_name = me
    if "results" in st.session_state:
        st.session_state.results["who"] = None  # so that it opens on the user again
