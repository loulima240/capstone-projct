"""
Results: the user uploads a photo or PDF of padel results, Claude reads it (documents.py), the code
checks it (schemas.check), and nothing is saved until the user picks their name and clicks Save.
The second tab shows what was saved, where the user can correct or delete it.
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

def score_text(match, mine):
    """The score from the user's side: their games first in each set."""
    pairs = [(s.team_1, s.team_2) if mine == "team_1" else (s.team_2, s.team_1) for s in match.sets]
    return " ".join(f"{a}-{b}" for a, b in pairs)


def names(text):
    """'Eva, Tom' -> ['Eva', 'Tom']"""
    return [name.strip() for name in text.split(",") if name.strip()]


def checked(row, me):
    """The row as the user left it, back into a Match (the user's pair as team_1), and its problems."""
    try:
        sets = [schemas.SetScore(team_1=int(a), team_2=int(b))
                for a, b in (games.split("-") for games in row["score"].split())]
    except ValueError:
        return None, ["the score must look like 6-4 3-6 10-8"]
    match = schemas.Match(team_1=[me, *names(row["partner"])], team_2=names(row["opponents"]),
                          sets=sets, winner="not shown")
    return match, schemas.check(match)


def show_saved():
    """The results saved so far, for one player: the user can correct a cell or delete a row."""
    results = store.make_results()
    rows = results.all_results()
    if message := st.session_state.pop("results_message", None):
        st.success(message)
    if not rows:
        st.info("Nothing saved yet.")
        return
    who = st.selectbox("Player", sorted({r["player"] for r in rows}), index=None, key="results_who")
    if who is None:
        return

    # Deleting cannot be undone, so the code asks first, with buttons, as the Coach does for goals.
    pending = st.session_state.get("results_delete")
    if pending and pending["player"] != who:  # the user picked another player: forget the question
        del st.session_state.results_delete
        pending = None
    if pending:
        pending = pending["ids"]
        st.warning(f"Delete {len(pending)} result(s) of {who}? This cannot be undone.")
        yes, no = st.columns(2)
        if yes.button("Yes, delete"):
            for result_id in pending:
                results.delete_result(result_id)
            st.session_state.results_message = f"{len(pending)} result(s) deleted."
        elif no.button("No, keep them"):
            st.session_state.results_message = "Nothing was deleted."
        else:
            return
        del st.session_state.results_delete
        st.rerun()

    mine = [r for r in rows if r["player"] == who]
    columns = ["player", "date", "event", "round", "partner", "opponents", "score"]  # player: to rename
    frame = pd.DataFrame([{"delete": False, **{c: r.get(c) or "" for c in columns}, "won": r["won"]}
                          for r in mine])
    table = st.data_editor(frame, hide_index=True, disabled=["won"], key=f"results_saved_{who}",
                           column_config={"delete": st.column_config.CheckboxColumn("Delete")})
    st.caption(f"{sum(r['won'] for r in mine)} won, {sum(not r['won'] for r in mine)} lost. "
               "Change a cell or tick Delete, then Apply. Won follows from the score.")
    if not st.button("Apply changes"):
        return
    problems, changed, to_delete = [], 0, []
    for old, new in zip(mine, table.to_dict("records"), strict=True):
        if new["delete"]:
            to_delete.append(old["id"])
            continue
        fields = {c: new[c] for c in columns}
        if fields == {c: old.get(c) or "" for c in columns}:
            continue
        match, found = checked(new, old.get("name") or who)
        if found:
            problems.append(f"{new['score']}: {'; '.join(found)}")
            continue
        results.update_result(old["id"], {**fields, "won": schemas.match_winner(match) == "team_1"})
        changed += 1
    for problem in problems:
        st.warning(f"Not changed, {problem}.")
    if problems:
        return
    if changed:
        st.session_state.results_message = f"{changed} result(s) changed."
    if to_delete:
        st.session_state.results_delete = {"player": who, "ids": to_delete}
    st.rerun()


def add_from_photo():
    """Read a photo, let the user pick their name and fix what the AI misread, then save."""
    upload = st.file_uploader("Photo or PDF", type=[suffix[1:] for suffix in documents.MEDIA_TYPES])
    if upload and st.button("Read the results"):
        with st.spinner("Reading..."):
            try:
                media_type = documents.MEDIA_TYPES[Path(upload.name).suffix.lower()]
                st.session_state.photo = documents.read_results(upload.getvalue(), media_type)
                for key in ("results_date", "results_me", "results_code", "results_name"):
                    st.session_state.pop(key, None)  # a new photo: its own date and names
            except Exception as error:  # the page stays up and says what went wrong
                st.session_state.pop("photo", None)
                st.error(f"The file could not be read ({type(error).__name__}). "
                         "Try again or another photo.")

    photo = st.session_state.get("photo")
    if photo is None:
        return
    if photo.kind == "not results":
        st.warning("This does not look like padel results.")
        return
    for problem in schemas.check_photo(photo, datetime.date.today()):
        st.warning(problem)

    st.subheader(photo.event or "Results")
    date = st.date_input("Date played", photo.date or datetime.date.today(), key="results_date")
    on_photo = sorted({name for match in photo.matches for name in match.team_1 + match.team_2})
    me = st.selectbox("Which name is you?", on_photo, index=None, key="results_me")
    with st.spinner("Reading the games..."):  # the first time after a start, about 30 s
        players = [row["player"] for row in tools.run_tool("list_players", {}, None).get("players", [])]
    # Someone with no recorded games is saved under their name, and picks that name next time.
    NEW = "New player: I have no recorded games"
    by_name = sorted({row["player"] for row in store.make_results().all_results()} - set(players))
    code = st.selectbox("Who are you in PadelBuddy?", [NEW, *by_name, *players], index=None,
                        key="results_code")
    if code == NEW:
        code = st.text_input("Your name, to find your results next time", me or "",
                             key="results_name").strip()
        if code in by_name or code in players:
            st.warning(f"{code} is already in the list above: pick it there to add to those results.")
            return
    if me is None or not code:
        return
    if code.endswith(("...", "…")) and code not in by_name:  # only a new name must be written in full
        st.warning("The name looks cut off: write it in full, so you and the coach can find it later.")
        return



    rows = []
    for match in photo.matches:
        if me not in match.team_1 + match.team_2:
            continue  # a tournament sheet holds other people's matches too
        mine, theirs = ("team_1", "team_2") if me in match.team_1 else ("team_2", "team_1")
        rows.append({"save": True, "round": match.round or "", "partner": ", ".join(
            n for n in getattr(match, mine) if n != me), "opponents": ", ".join(getattr(match, theirs)),
            "score": score_text(match, mine)})
    if not rows:
        st.info(f"No match with {me} was found.")
        return

    # The AI can misread a name or a score: the user corrects it here, and the code checks it again.
    table = st.data_editor(pd.DataFrame(rows), hide_index=True, key="results_matches",
                           column_config={"save": st.column_config.CheckboxColumn("Save")})
    st.caption("Fix any name or score the AI misread. "
               "Score: your games first in each set, e.g. 6-4 3-6 10-8.")

    ready = []
    for number, row in enumerate(table.to_dict("records"), 1):
        match, problems = checked(row, me)
        if problems:
            st.warning(f"Match {number} ({row['score']}) cannot be saved: {'; '.join(problems)}.")
        elif row["save"]:
            ready.append({**row, "won": schemas.match_winner(match) == "team_1"})

    if st.button(f"Save {len(ready)} result(s)", type="primary", disabled=not ready):
        for row in ready:
            store.make_results().add_result({
                "player": code, "name": me, "event": photo.event, "date": str(date), "round": row["round"],
                "partner": row["partner"], "opponents": row["opponents"], "score": row["score"],
                "won": row["won"]})
        for key in ("photo", "results_date", "results_me", "results_code", "results_name", "results_matches"):
            st.session_state.pop(key, None)  # a clean page for the next photo
        st.session_state.results_who = code  # the Saved results tab opens on this player
        st.success(f"Saved {len(ready)} result(s). See them in Saved results, or ask the coach.")


add, saved = st.tabs(["Add from a photo", "Saved results"])
with add:
    add_from_photo()
with saved:
    show_saved()
