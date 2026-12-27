"""
Results: the user uploads a photo or PDF of padel results, Claude reads it (documents.py), the code
checks it (schemas.check), and nothing is saved until the user picks their name and clicks Save.
"""
import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from padelbuddy import config, documents, schemas, store, tools, tracing

st.title("Results")
st.caption("Upload a photo or PDF of a match or a tournament sheet. An AI reads it: check the table "
           "before you save. These results have the score only, no shot statistics.")
if not config.API_KEY:
    st.error("No API key: set ANTHROPIC_API_KEY in .env, or in the app's secrets when it is online.")
    st.stop()
tracing.setup()

upload = st.file_uploader("Photo or PDF", type=[suffix[1:] for suffix in documents.MEDIA_TYPES])
if upload and st.button("Read the results"):
    with st.spinner("Reading..."):
        try:
            media_type = documents.MEDIA_TYPES[Path(upload.name).suffix.lower()]
            st.session_state.photo = documents.read_results(upload.getvalue(), media_type)
        except Exception as error:  # the page stays up and says what went wrong
            st.session_state.pop("photo", None)
            st.error(f"The file could not be read ({type(error).__name__}). Try again or another photo.")

photo = st.session_state.get("photo")
if photo is None:
    st.stop()
if photo.kind == "not results":
    st.warning("This does not look like padel results.")
    st.stop()
for problem in schemas.check_photo(photo, datetime.date.today()):
    st.warning(problem)

st.subheader(photo.event or "Results")
date = st.date_input("Date played", photo.date or datetime.date.today())
names = sorted({name for match in photo.matches for name in match.team_1 + match.team_2})
me = st.selectbox("Which name is you?", names, index=None)
players = [row["player"] for row in tools.run_tool("list_players", {}, None).get("players", [])]
# Someone with no recorded games is saved under their name, and picks that name next time.
NEW = "New player: I have no recorded games"
by_name = sorted({row["player"] for row in store.make_results().all_results()} - set(players))
code = st.selectbox("Who are you in PadelBuddy?", [NEW, *by_name, *players], index=None)
if code == NEW:
    code = st.text_input("Your name, to find your results next time", me or "").strip()
    if code in by_name or code in players:
        st.warning(f"{code} is already in the list above: pick it there to add to those results.")
        st.stop()
if me is None or not code:
    st.stop()


def score_text(match, mine):
    """The score from the user's side: their games first in each set."""
    pairs = [(s.team_1, s.team_2) if mine == "team_1" else (s.team_2, s.team_1) for s in match.sets]
    return " ".join(f"{a}-{b}" for a, b in pairs)


rows = []
for match in photo.matches:
    if me not in match.team_1 + match.team_2:
        continue  # a tournament sheet holds other people's matches too
    mine, theirs = ("team_1", "team_2") if me in match.team_1 else ("team_2", "team_1")
    problems = schemas.check(match)
    rows.append({"save": not problems, "round": match.round or "", "partner": ", ".join(
        n for n in getattr(match, mine) if n != me), "opponents": ", ".join(getattr(match, theirs)),
        "score": score_text(match, mine), "won": schemas.match_winner(match) == mine,
        "problems": "; ".join(problems)})
if not rows:
    st.info(f"No match with {me} was found.")
    st.stop()

table = st.data_editor(pd.DataFrame(rows), hide_index=True,
                       disabled=["round", "partner", "opponents", "score", "won", "problems"],
                       column_config={"save": st.column_config.CheckboxColumn("Save")})
st.caption("Only matches without problems can be saved. Score: your games first in each set.")

if st.button("Save", type="primary"):
    saved = 0
    for row, keep in zip(rows, table["save"], strict=True):
        if not keep or row["problems"]:
            continue
        store.make_results().add_result({
            "player": code, "name": me, "event": photo.event, "date": str(date), "round": row["round"],
            "partner": row["partner"], "opponents": row["opponents"], "score": row["score"],
            "won": row["won"]})
        saved += 1
    st.session_state.pop("photo")
    st.success(f"Saved {saved} result(s). Ask the coach about them on the Coach page.")
