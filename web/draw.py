"""
Draws a page of ours inside Streamlit. A page is one file of JavaScript (home.js, players.js) with what
they share (common.js), the help (help.js, with its questions in help_questions.js), the court in 3D
(court.js), the window to sign up or in (account.js) and the look (style.css). `data` goes to the
JavaScript, with the players' names; what the user chooses there comes back in the result: `player` (a
code), `match` (a game), `only` (whose matches), `act` (what to do, with its details, such as {"do": "ask",
"text": ...}), `page` (a page of the menu), `news` (nothing was chosen: only read again), `friend` (the code
of a friend's link, after signing in with Google) and `back` (the token of a browser that is still signed
in: visitor.py).
loading() is what shows while the data is read.
"""
import base64
from contextlib import contextmanager
from functools import cache, partial

import streamlit as st

from padelbuddy import config, names
from web import visitor

WEB = config.ROOT / "web"


def full_window():
    """Hides Streamlit's own menu and margins on this page, so that the drawing fills the window. Streamlit
    also fades what it is about to draw again: Club asks for news all the time, and the page would blink."""
    st.html("""<style>
    [data-testid="stHeader"], [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"] {display: none}
    [data-testid="stMainBlockContainer"] {max-width: none; padding: 0}
    [data-testid="stVerticalBlock"] {gap: 0}
    [data-testid="stElementContainer"][data-stale="true"] {opacity: 1 !important; transition: none !important}
    </style>""")


@contextmanager
def loading(text, whole=True):
    """Our own waiting screen, while the lines inside `with loading(...)` read the data. It shows only when
    the wait is long enough to notice. It covers the window, or only its own place with whole=False."""
    screen = st.empty()
    screen.html(f"""<style>
    .pb-wait {{position: {"fixed" if whole else "relative"}; inset: 0; z-index: 9;
      min-height: 60vh; display: grid; place-content: center; justify-items: center;
      gap: 26px; color: #fff;
      background: radial-gradient(90% 80% at 50% 45%, #1456c4, #0a2f78 60%, #07142e);
      font: 600 19px Archivo, "Helvetica Neue", Arial, sans-serif; animation: pb-show .3s .25s both}}
    .pb-wait i {{width: 34px; height: 34px; border-radius: 50%; background: #dcff3c;
      animation: pb-hop .45s cubic-bezier(.3, .6, .5, 1) infinite alternate}}
    .pb-wait b {{width: 64px; height: 4px; margin-top: -22px; border-radius: 9px; background: #ffffff80}}
    @keyframes pb-show {{from {{opacity: 0}}}}
    @keyframes pb-hop {{from {{transform: scale(1.12, .86)}} to {{transform: translateY(-58px)}}}}
    @media (prefers-reduced-motion: reduce) {{.pb-wait i {{animation: none}}}}
    </style><div class="pb-wait" role="status"><i></i><b></b>{text}</div>""")
    try:
        yield
    finally:
        screen.empty()


def no_games():
    """What a page says when it could not read the games: on the site, or on a computer without them."""
    if config.MONGODB_URI:
        st.error("We cannot reach the games right now. Wait a minute and reload the page.")
    else:
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")


def sorry():
    """What the user sees when the database does not answer, over whatever the page had drawn."""
    st.html("""<div role="alert" style="position: fixed; inset: 0; z-index: 99; display: grid;
      place-content: center; gap: 14px; padding: 24px; text-align: center; color: #fff; background: #07142e;
      font: 400 19px/1.4 Archivo, 'Helvetica Neue', Arial, sans-serif">
      <b style="font-size: 34px; line-height: 1.1">We cannot reach the data right now.</b>
      <span>Wait a minute and reload the page.
        If you were saving something, check that it is there.</span>
      <a href="/" target="_self" style="color: #dcff3c">Open PadelBuddy again</a></div>""")


def cartoon():
    """web/blame.webp, for the warnings of Coach and Results, as an address that the page can show."""
    return "data:image/webp;base64," + base64.b64encode((WEB / "blame.webp").read_bytes()).decode()


def component(name):
    # style.css is the last one: read() takes the others as JavaScript
    order = ("common.js", "help_questions.js", "help.js", "court.js", "account.js", f"{name}.js", "style.css")
    files = [WEB / file for file in order]
    return read(name, *files, changed=max(file.stat().st_mtime for file in files))


@cache  # the files are read again only when one of them changed: the site takes new ones without restarting
def read(name, *files, changed):
    *scripts, style = [file.read_text(encoding="utf-8") for file in files]
    return st.components.v2.component(name, css=style, js="".join(scripts))


def draw(name, data, key):
    """Draws the page called `name`. A click that opens another page goes straight to it, in follow()."""
    leave = partial(follow, name, key)
    return component(name)(key=key, data={**data, "people": names.NAMES, **visitor.for_the_page()},
                           on_player_change=leave, on_back_change=partial(visitor.back, key),
                           on_match_change=leave, on_page_change=leave,
                           on_only_change=lambda: None, on_act_change=lambda: None,
                           on_news_change=lambda: None, on_friend_change=leave)


def follow(name, key):
    """Goes to what the user chose: a player's page, a match or another page of the menu. Streamlit calls it
    before it runs the page again, so the page that the user is leaving is not worked out once more."""
    result = st.session_state.get(key)
    if result is None:  # the click came while this page was being changed for another: it opens again
        return
    if result.player:
        st.session_state.players_name = result.player
        go("players", name)
    if result.match:
        if name != "matches":
            st.session_state.matches_player = None  # the match may not be of the player chosen before
        st.session_state.matches_match = result.match
        go("matches", name)
    if result.friend:
        st.session_state.friend_code, st.session_state.friend_yes = result.friend, True
        go("friend", name)
    if result.page:
        if result.page == "Welcome":
            st.session_state.came_from = name  # after signing in, the person goes back there
        go(result.page.lower(), name)


def go(page, here):
    if page != here:
        st.switch_page(f"pages/{page}.py")
