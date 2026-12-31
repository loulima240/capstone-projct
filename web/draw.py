"""
Draws our own pages inside Streamlit. Each page is one JavaScript file (home.js, players.js), and they share
common.js, the help (help.js, help_questions.js and tours.js), the 3D court (court.js), the window to sign
up or sign in (account.js) and the styles (style.css). `data` goes to the JavaScript with the players'
names, and what the user chooses there comes back in the result, in one of these:

player  the code of a player
match   a game
only    the player whose matches to show
act     what to do, with its details, such as {"do": "ask", "text": ...}
page    a page of the menu
news    nothing was chosen, the page only wants to read the data again
friend  the code of a friend's link, after signing in with Google
toured  the tours that the person saw to the end, to win their points
back    the token of a browser that is still signed in (visitor.py)

loading() shows the waiting screen while the data is read.
"""
import base64
from contextlib import contextmanager
from functools import cache, partial

import streamlit as st

from padelbuddy import config, names
from web import visitor

WEB = config.ROOT / "web"


def full_window():
    """Hides Streamlit's menu and margins, so that our drawing fills the window, and makes what is behind the
    pages blue, like the waiting screen. app.py calls it for all the pages. Streamlit deletes what a page drew
    when the user opens another one, so without that call its white page with the menu at the side would show
    until the new page is ready. Each page calls it too, because when the app has just started and the first
    visitor opens the address of a page, Streamlit runs that page without app.py. A page that only has a
    title and an error keeps the menu, so that the user can leave it. Streamlit also makes the page paler
    while it draws it again, and Club would blink every time it asks for news. And it draws a grey frame
    around the page after a tap on a phone."""
    st.html("""<style>
    .stApp:not(:has([data-testid="stAlert"])) {
      background: radial-gradient(90% 80% at 50% 45%, #1456c4, #0a2f78 60%, #07142e)}
    .stApp:not(:has([data-testid="stHeading"])) {
      [data-testid="stHeader"], [data-testid="stSidebar"],
      [data-testid="stSidebarCollapsedControl"] {display: none}
      [data-testid="stMainBlockContainer"] {max-width: none; padding: 0}
      [data-testid="stVerticalBlock"] {gap: 0}
    }
    [data-testid="stElementContainer"][data-stale="true"] {opacity: 1 !important; transition: none !important}
    [data-testid="stMain"]:focus-visible::before {display: none}
    </style>""")


@contextmanager
def loading(text, whole=True):
    """Our own waiting screen, for the code inside `with loading(...)`. It only appears if the wait is
    long enough to notice. It covers the whole window, or only its own place with whole=False."""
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
    """The message when a page can't read the games, on the site or on a computer without them."""
    if config.MONGODB_URI:
        st.error("We cannot reach the games right now. Wait a minute and reload the page.")
    else:
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")


def sorry():
    """The message when the database doesn't answer. It goes over what the page had already drawn."""
    st.html("""<div role="alert" style="position: fixed; inset: 0; z-index: 99; display: grid;
      place-content: center; gap: 14px; padding: 24px; text-align: center; color: #fff; background: #07142e;
      font: 400 19px/1.4 Archivo, 'Helvetica Neue', Arial, sans-serif">
      <b style="font-size: 34px; line-height: 1.1">We cannot reach the data right now.</b>
      <span>Wait a minute and reload the page.
        If you were saving something, check that it is there.</span>
      <a href="/" target="_self" style="color: #dcff3c">Open PadelBuddy again</a></div>""")


def cartoon():
    """Returns web/blame.webp as an address that the page can show, for the warnings of Coach and
    Results."""
    return "data:image/webp;base64," + base64.b64encode((WEB / "blame.webp").read_bytes()).decode()


def example():
    """Returns web/example_sheet.webp as an address that the page can show, for Results before there is a
    photo. We made this picture on the computer, and its names are invented."""
    return "data:image/webp;base64," + base64.b64encode((WEB / "example_sheet.webp").read_bytes()).decode()


def component(name):
    # style.css is the last one, and read() reads the others as JavaScript
    order = ("common.js", "help_questions.js", "tours.js", "help.js", "court.js", "account.js", f"{name}.js",
             "style.css")
    files = [WEB / file for file in order]
    return read(name, *files, changed=max(file.stat().st_mtime for file in files))


# The files are only read again if one of them changed, so the site gets the new ones without restarting.
@cache
def read(name, *files, changed):
    *scripts, style = [file.read_text(encoding="utf-8") for file in files]
    return st.components.v2.component(name, css=style, js="".join(scripts))


def draw(name, data, key):
    """Draws the page called `name`. If a click opens another page, follow() goes straight to it."""
    leave = partial(follow, name, key)
    return component(name)(key=key, data={**data, "people": names.NAMES, **visitor.for_the_page()},
                           on_player_change=leave, on_back_change=partial(visitor.back, key),
                           on_toured_change=partial(visitor.toured, key),
                           on_match_change=leave, on_page_change=leave,
                           on_only_change=lambda: None, on_act_change=lambda: None,
                           on_news_change=lambda: None, on_friend_change=leave)


def follow(name, key):
    """Opens what the user chose, which can be a player's page, a match or another page of the menu.
    Streamlit calls it before running the page again, so we don't calculate the page that the user is
    leaving."""
    result = st.session_state.get(key)
    if result is None:  # the page was changing when the click came, so it opens again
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
            st.session_state.came_from = name  # we go back to this page after the person signs in
        go(result.page.lower(), name)


def go(page, here):
    if page != here:
        st.switch_page(f"pages/{page}.py")
