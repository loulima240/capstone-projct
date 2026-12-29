"""
Who is visiting: signed in or not, and which player they are. The rules are in accounts.py; this file
keeps the answer in st.session_state, for the pages: `account` (None: nobody signed in), `me` (the player
that the pages open on) and `token` (what the browser must keep; empty: it must forget it).
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import accounts, names, store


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
    return now


def use_key(key):
    """The visitor gives their own Claude key, or takes it back (empty). It stays only in st.session_state:
    in the memory of this visit, never in the database, in the browser or in the traces."""
    from padelbuddy import llm  # here: the pages without AI open faster without it

    key = key.strip()
    problem = llm.key_problem(key) if key else None
    if not problem:
        st.session_state.api_key = key or None
    st.session_state.key_problem = problem


def key_state():
    """What the page may know: whether there is a key, never the key itself."""
    return {"own": bool(st.session_state.get("api_key")),
            "problem": st.session_state.pop("key_problem", None)}


def leave():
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
