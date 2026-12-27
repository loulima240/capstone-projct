"""
Players: one player's page, drawn by us instead of with Streamlit's own widgets.

player_page.py works out the numbers, web/players.js draws them and web/players.css is the look.
Streamlit's custom component joins the three: `data` goes to the JavaScript, and what the user chooses
there (another player, another page) comes back in `result`.
"""
import streamlit as st

from padelbuddy import config, player_page, tools

WEB = config.ROOT / "web"

with st.spinner("Reading the games..."):  # only the first time: data.py keeps the tables
    listed = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in listed:
    st.title("Players")
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

names = [row["player"] for row in listed["players"]]
chosen = st.session_state.get("players_name")
if chosen not in names:
    chosen = max(listed["players"], key=lambda row: row["games"])["player"]  # the one with most games

# Only on this page: hide Streamlit's own menu and margins, so that the drawing fills the window.
st.html("""<style>
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display: none}
[data-testid="stMainBlockContainer"] {max-width: none; padding: 0}
</style>""")

show = st.components.v2.component("players", css=(WEB / "players.css").read_text(encoding="utf-8"),
                                  js=(WEB / "players.js").read_text(encoding="utf-8"))
with st.spinner("Reading the shots..."):  # only the first time for each player
    player = player_page.page_data(chosen)
result = show(key="players", data={"names": names, "player": player},
              on_name_change=lambda: None, on_page_change=lambda: None)

if result.name and result.name != chosen:
    st.session_state.players_name = result.name
    st.rerun()
if result.page and result.page != "Players":
    st.switch_page(f"pages/{result.page.lower()}.py")
