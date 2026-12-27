"""
Draws a page of ours inside Streamlit. A page is one file of JavaScript (home.js, players.js) with what
they share (common.js) and the look (style.css). `data` goes to the JavaScript, with the players' names;
what the user chooses there comes back in the result: `player` (a code), `match` (a game), `only` (whose
matches), `act` (what to do, with its details, such as {"do": "ask", "text": ...}) and `page` (a page of
the menu).
"""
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


def draw(name, data, key):
    script = "".join((WEB / file).read_text(encoding="utf-8") for file in ("common.js", f"{name}.js"))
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
