"""
Home: what the app does, the season in numbers and the leaders. The drawing is in web/home.js.
The top is drawn first, because reading the games takes a while the first time.
"""
import streamlit as st

from padelbuddy import leaders
from web import draw

draw.full_window()
top = draw.draw("home", {"part": "top"}, key="home_top")
draw.follow(top, "Home")

try:
    with st.spinner("Reading the games..."):
        season = {"part": "season", "totals": leaders.season_totals(), "min_games": leaders.MIN_GAMES,
                  "metrics": [{"title": title, "unit": unit, "rows": leaders.leaders(key)}
                              for key, (title, unit, _) in leaders.METRICS.items()]}
except Exception:  # no file or no database: the page still opens
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()
draw.follow(draw.draw("home", season, key="home_season"), "Home")
