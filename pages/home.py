"""Início: greeting and a summary of the house. Step 2 fills it with the records."""
import streamlit as st

from padelbuddy import config, texts

st.title(config.APP_NAME)
st.caption(texts.TAGLINE)
st.info(texts.COMING_SOON)
