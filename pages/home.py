"""Home: what the app is and where to go. A later step adds a summary of the player."""
import streamlit as st

with st.container(key="hero"):  # style.css puts the court behind this container
    st.title("Understand how you play padel")
    st.markdown("See what you do well, who you win with and what to practise next.")
    with st.container(horizontal=True):
        if st.button("Ask the coach", type="primary", icon=":material/chat:"):
            st.switch_page("pages/coach.py")
        if st.button("See the players", icon=":material/groups:"):
            st.switch_page("pages/players.py")
