"""
The PadelBuddy web app.

Run with:  uv run streamlit run app.py

This file only sets the page and the navigation. Each page lives in pages/ and
decides nothing on its own: it shows what the layers below return.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import config, warm_up
from web import draw, feedback, visitor

st.set_page_config(page_title=config.APP_NAME, page_icon=":tennis:", layout="centered")
warm_up.start()

PAGES = [
    st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("pages/players.py", title="Players", icon=":material/groups:"),
    st.Page("pages/matches.py", title="Matches", icon=":material/sports_tennis:"),
    st.Page("pages/club.py", title="Club", icon=":material/diversity_3:"),
    st.Page("pages/coach.py", title="Coach", icon=":material/chat:"),
    st.Page("pages/results.py", title="Results", icon=":material/photo_camera:"),
    st.Page("pages/profile.py", title="Profile", icon=":material/person:"),
    st.Page("pages/welcome.py", title="Welcome", icon=":material/waving_hand:"),
    st.Page("pages/start.py", title="Start", icon=":material/flag:"),
    st.Page("pages/friend.py", title="Friend", icon=":material/person_add:"),
    st.Page("pages/about.py", title="About", icon=":material/info:"),
    st.Page("pages/privacy.py", title="Privacy", icon=":material/shield:"),
]

try:
    visitor.arrive()
    visitor.here()
    page = st.navigation(PAGES)
    feedback.window(page.title)
    page.run()
except PyMongoError as error:  # on any page, while it opens or saves
    print(f"The database failed ({type(error).__name__}).")  # for the log of the app, without the address
    draw.sorry()
