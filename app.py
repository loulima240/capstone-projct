"""
The HouseAssistant web app.

Run with:  uv run streamlit run app.py

This file only sets the page and the navigation. Each page lives in pages/ and
decides nothing on its own: it shows what the layers below return.
"""
import streamlit as st

from houseassistant import config, texts

st.set_page_config(page_title=config.APP_NAME, page_icon=":house:", layout="centered")

PAGES = [
    st.Page("pages/home.py", title=texts.NAV["home"], icon=":material/home:", default=True),
    st.Page("pages/tasks.py", title=texts.NAV["tasks"], icon=":material/checklist:"),
    st.Page("pages/expenses.py", title=texts.NAV["expenses"], icon=":material/receipt_long:"),
    st.Page("pages/shopping.py", title=texts.NAV["shopping"], icon=":material/shopping_basket:"),
    st.Page("pages/calendar.py", title=texts.NAV["calendar"], icon=":material/calendar_month:"),
    st.Page("pages/assistant.py", title=texts.NAV["assistant"], icon=":material/chat:"),
    st.Page("pages/worker.py", title=texts.NAV["worker"], icon=":material/cleaning_services:"),
    st.Page("pages/profile.py", title=texts.NAV["profile"], icon=":material/person:"),
]

st.navigation(PAGES).run()
