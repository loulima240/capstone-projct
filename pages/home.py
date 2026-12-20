"""Home: greeting and a summary of the player. A later step fills it with the data."""
import streamlit as st

from padelbuddy import config

st.title(config.APP_NAME)
st.caption("Understand how you play, who you play best with and what to practise next.")
st.info("Coming soon.")
