"""
The window to report a problem or give an idea, over the page where the person is. padelbuddy/feedback.py
checks and saves the report, web/feedback.js draws the window. app.py puts it on every page.
"""
import streamlit as st
from pymongo.errors import PyMongoError

from padelbuddy import feedback
from web import draw

KEY = "feedback_window"


@st.fragment  # sending a report runs only this: the page stays as it was, and the coach is not cut off
def window(place):
    """place: the title of the page where the person is."""
    files = [draw.WEB / "feedback.js", draw.WEB / "style.css"]
    component = draw.read("feedback", *files, changed=max(file.stat().st_mtime for file in files))
    component(key=KEY, on_report_change=save, data={
        "place": place, "places": feedback.PLACES, "max": feedback.MAX,
        "answer": st.session_state.get("feedback_answer")})


def save():
    """Streamlit calls it when a report arrives. The answer has the number of the report it is about."""
    report = dict(st.session_state[KEY].report)
    number = report.pop("number", None)
    try:
        problem = feedback.send(report)
    except PyMongoError:  # the text stays in the window
        problem = "It was not saved, because the database did not answer. Try again in a minute."
    st.session_state.feedback_answer = {"number": number, "problem": problem}
