"""Assistant: placeholder until its step of the plan."""
import streamlit as st

from houseassistant import texts

st.title(texts.NAV["assistant"])
st.caption(texts.AI_NOTICE)
st.info(f"{texts.COMING_SOON}. {texts.PLACEHOLDERS['assistant']}")
