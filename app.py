"""
The PadelBuddy web app.

Run with:  uv run streamlit run app.py

This file sets up the page and the navigation. The pages are in pages/, and they
only show what the code in padelbuddy/ returns.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import config, warm_up
from web import draw, feedback, visitor

st.set_page_config(page_title=config.APP_NAME, page_icon=config.ROOT / "web" / "icon.png",
                   layout="centered")
draw.full_window()
warm_up.start()


def home():
    """Home's address is the main one of the site. This page sends there whoever opens /home, because
    Streamlit would say that the page was not found."""
    st.switch_page("pages/home.py")


PAGES = [
    # Two pages can't have the same address, so Home gives its own ("home") to the function above.
    st.Page("pages/home.py", title="Home", icon=":material/home:", default=True, url_path="main"),
    st.Page(home, title="Home", url_path="home"),
    st.Page("pages/players.py", title="Players", icon=":material/groups:"),
    st.Page("pages/matches.py", title="Matches", icon=":material/sports_tennis:"),
    st.Page("pages/club.py", title="Club", icon=":material/diversity_3:"),
    st.Page("pages/coach.py", title="Coach", icon=":material/chat:"),
    st.Page("pages/results.py", title="Results", icon=":material/photo_camera:"),
    st.Page("pages/profile.py", title="Profile", icon=":material/person:"),
    st.Page("pages/points.py", title="Points", icon=":material/redeem:"),
    st.Page("pages/welcome.py", title="Welcome", icon=":material/waving_hand:"),
    st.Page("pages/start.py", title="Start", icon=":material/flag:"),
    st.Page("pages/friend.py", title="Friend", icon=":material/person_add:"),
    st.Page("pages/about.py", title="About", icon=":material/info:"),
    st.Page("pages/privacy.py", title="Privacy", icon=":material/shield:"),
    st.Page("pages/terms.py", title="Terms", icon=":material/gavel:"),
    st.Page("pages/agree.py", title="Agree", icon=":material/check_box:"),
]

try:
    visitor.arrive()
    visitor.here()
    page = st.navigation(PAGES)
    if st.session_state.get("waiting") and page.title not in ("Agree", "Terms", "Privacy"):
        st.switch_page("pages/agree.py")  # they have to accept the terms before they enter
    feedback.window(page.title)
    page.run()
except PyMongoError as error:  # can happen on any page, when it loads or saves data
    print(f"The database failed ({type(error).__name__}).")  # for the app log, without the address
    draw.sorry()
