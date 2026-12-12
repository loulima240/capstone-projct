"""
The PadelBuddy web app.

Run with:  uv run streamlit run app.py

This file only sets the page and the navigation. Each page lives in pages/ and
decides nothing on its own: it shows what the layers below return.
"""
import streamlit as st

from padelbuddy import config, texts

st.set_page_config(page_title=config.APP_NAME, page_icon=":tennis:", layout="centered")

PAGES = [
    st.Page("pages/home.py", title=texts.NAV["home"], icon=":material/home:", default=True),
    st.Page("pages/players.py", title=texts.NAV["players"], icon=":material/groups:"),
    st.Page("pages/matches.py", title=texts.NAV["matches"], icon=":material/sports_tennis:"),
    st.Page("pages/coach.py", title=texts.NAV["coach"], icon=":material/chat:"),
    st.Page("pages/profile.py", title=texts.NAV["profile"], icon=":material/person:"),
]

st.navigation(PAGES).run()
