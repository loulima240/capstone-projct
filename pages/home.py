"""
Home page, with what the app does, the season in numbers and the leaders. With an account it also shows what
there is to do, which is the next game, what to practise and the last match (home_page.py). web/home.js
draws it. If someone signed up with a name similar to a recorded player's, we ask at the top if it is them.
The top is drawn first, because reading the games takes a while the first time.
"""
import streamlit as st

from padelbuddy import accounts
from web import draw, visitor

if not st.session_state.get("account") and not st.session_state.get("welcomed"):
    st.switch_page("pages/welcome.py")  # the first page for someone without an account, once per visit

draw.full_window()
account = st.session_state.get("account")
me = account["player"] if account else None
maybe = accounts.looks_like(account) if account else None
if account and account.get("new") and not maybe:  # the first steps come after that question
    st.switch_page("pages/start.py")
top = draw.draw("home", {"part": "top", "me": me, "maybe": maybe}, key="home_top")

if maybe and (action := top.act):
    try:
        account = accounts.play_as(account, maybe) if action["yes"] else accounts.not_them(account)
    except accounts.Problem:  # somebody else took that player a moment ago
        account = accounts.not_them(account)
    visitor.enter(account)
    st.rerun()

if me:
    try:
        with draw.loading("Looking at your week...", whole=False):
            from padelbuddy import home_page

            to_do = home_page.to_do(me)
        draw.draw("home", {"part": "today", "me": me, **to_do}, key="home_today")
    except Exception:  # we can't read the games, and the code below shows the message
        pass

try:
    with draw.loading("Reading the season...", whole=False):
        # We import these here because they take seconds to load the first time, and this way the page is
        # already open.
        from padelbuddy import data, leaders, match_page, player_page

        newest = dict(match_page.match_rows()[0])  # the match used in the pictures of the last part
        newest["squares"] = player_page.squares(data.game_positions(newest["id"]).dropna(subset=["x", "y"]))
        season = {"part": "season", "totals": leaders.season_totals(), "min_games": leaders.MIN_GAMES,
                  "newest": newest,
                  "metrics": [{"title": title, "unit": unit, "rows": leaders.leaders(key)}
                              for key, (title, unit, _) in leaders.METRICS.items()]}
except Exception:  # no file or no database, but the page still opens
    draw.no_games()
    st.stop()
draw.draw("home", season, key="home_season")
