"""Início: greeting and a summary of the player. A later step fills it with the data."""
import streamlit as st

from padelbuddy import config, texts

st.title(config.APP_NAME)
st.caption(texts.TAGLINE)
st.info(texts.COMING_SOON)
