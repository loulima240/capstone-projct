"""
Draws a page of ours inside Streamlit. A page is one file of JavaScript (home.js, players.js) with what
they share (common.js), the court in 3D (court.js) and the look (style.css). `data` goes to the
JavaScript, with the players' names; what the user chooses there comes back in the result: `player` (a
code), `match` (a game), `only` (whose matches), `act` (what to do, with its details, such as {"do":
"ask", "text": ...}) and `page` (a page of the menu). loading() is what shows while the data is read.
"""
from contextlib import contextmanager

import streamlit as st

from padelbuddy import config, names

WEB = config.ROOT / "web"


def full_window():
    """Hides Streamlit's own menu and margins on this page, so that the drawing fills the window."""
    st.html("""<style>
    [data-testid="stHeader"], [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"] {display: none}
    [data-testid="stMainBlockContainer"] {max-width: none; padding: 0}
    [data-testid="stVerticalBlock"] {gap: 0}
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


def draw(name, data, key):
    files = ("common.js", "court.js", f"{name}.js")
    script = "".join((WEB / file).read_text(encoding="utf-8") for file in files)
    show = st.components.v2.component(name, css=(WEB / "style.css").read_text(encoding="utf-8"), js=script)
    return show(key=key, data={**data, "people": names.NAMES}, on_player_change=lambda: None,
                on_match_change=lambda: None, on_only_change=lambda: None,
                on_act_change=lambda: None, on_page_change=lambda: None)


def follow(result, here):
    """Goes to what the user chose: a player's page, a match or another page of the menu."""
    if result.player:
        st.session_state.players_name = result.player
        st.switch_page("pages/players.py")
    if result.match:
        st.session_state.matches_player, st.session_state.matches_match = None, result.match
        st.switch_page("pages/matches.py")
    if result.page and result.page != here:
        st.switch_page(f"pages/{result.page.lower()}.py")
