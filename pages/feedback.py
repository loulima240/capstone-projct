"""
Report a problem: anybody says what is broken in the site, or gives an idea. feedback.py checks and saves it,
web/feedback.js draws the form. draw.follow() says which page the person came from, to choose it in the form.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import feedback
from web import draw

state = st.session_state.setdefault("feedback", {})  # what was written, and what came of it
draw.full_window()
result = draw.draw("feedback", {"places": feedback.PLACES, "max": feedback.MAX, "written": state},
                   key="feedback_page")

if action := result.act:
    if action["do"] == "again":
        st.session_state.feedback = {}
    else:
        fields = {key: value for key, value in action.items() if key != "do"}
        try:
            problem = feedback.send(fields)
        except PyMongoError:  # the text stays in the form
            problem = "Your report was not saved, because the database did not answer. Try again in a minute."
        st.session_state.feedback = {**fields, "problem": problem} if problem else {"sent": True}
    st.rerun()
