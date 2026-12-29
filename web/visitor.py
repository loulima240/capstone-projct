"""
Who is visiting: signed in or not, and which player they are. The rules are in accounts.py; this file
keeps the answer in st.session_state, for the pages: `account` (None: nobody signed in), `me` (the player
that the pages open on) and `token` (what the browser must keep; empty: it must forget it).
"""
import datetime

import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts, friends, names, store

NEWS = datetime.timedelta(seconds=45)  # between two times that we save that a person is here


def google_ready():
    """Whether the secrets of the app have the [auth] part that st.login() needs."""
    try:
        return "auth" in st.secrets
    except FileNotFoundError:
        return False


def arrive():
    """On each run of the app: who comes back from Google's page has signed in."""
    known = st.user.get("is_logged_in") and st.user.get("email_verified")
    if known and not st.session_state.get("account"):
        enter(accounts.with_google(st.user.email, st.user.get("name")))


def for_the_page():
    return {"account": bool(st.session_state.get("account")), "token": st.session_state.get("token")}


def back(key):
    """A browser that signed in before gives its token back."""
    result = st.session_state.get(key)
    if result is None or not result.back or st.session_state.get("account"):
        return
    try:
        account = accounts.back(result.back)
    except PyMongoError:  # the browser keeps its token, for when the database answers again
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
    """The account as it is now, for the pages that write. In another tab or computer it may have been
    deleted, taken back by the owner of the email with Google, or given another player."""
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
    """On each run of the app: who is signed in is online, for their friends, also on the pages that do not
    call account()."""
    if st.session_state.get("account") and news_due():
        account()


def news_due():
    last = st.session_state.get("here_at")
    return last is None or accounts.now() - last >= NEWS


def join(action):
    """What the form of account.js asks for: to sign up, to sign in or to go to Google. Returns what is
    wrong, in words for the page, or None when the person is in."""
    if action["do"] == "google":
        st.login()
        st.stop()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        known = accounts.sign_up(fields) if action["do"] == "sign_up" else accounts.sign_in(fields)
        token = accounts.new_session(known["email"])
    except accounts.Problem as problem:
        return str(problem)
    except PyMongoError:  # no database: the form says it, and the rest of the site can still be tried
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
    """The user says which player they are (None: nobody), and the other pages open on that player.
    recorded=False: a new player, without games to show."""
    st.session_state.me = me
    st.session_state.matches_player = me if recorded else None
    if recorded:
        st.session_state.players_name = me
    if "results" in st.session_state:
        st.session_state.results["who"] = None  # it opens on the user again
