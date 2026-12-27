"""
The PadelBuddy web app.

Run with:  uv run streamlit run app.py

This file only sets the page, its look and the navigation. Each page lives in pages/ and
decides nothing on its own: it shows what the layers below return.
"""
import streamlit as st

from padelbuddy import config

st.set_page_config(page_title=config.APP_NAME, page_icon=":tennis:", layout="centered")
st.logo("static/logo.svg", size="large")
st.html(config.ROOT / "style.css")  # the look: colours in .streamlit/config.toml, the rest in style.css

PAGES = [
    st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("pages/players.py", title="Players", icon=":material/groups:"),
    st.Page("pages/matches.py", title="Matches", icon=":material/sports_tennis:"),
    st.Page("pages/coach.py", title="Coach", icon=":material/chat:"),
    st.Page("pages/results.py", title="Results", icon=":material/photo_camera:"),
    st.Page("pages/profile.py", title="Profile", icon=":material/person:"),
]

# Streamlit forgets a widget's value while another page runs. Copying the Results page's choices
# into session_state here, on every page, keeps them for when the user comes back.
for key in ("results_date", "results_me", "results_code", "results_name", "results_who"):
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

st.navigation(PAGES, position="top").run()
