"""
Results page. The user uploads a photo or PDF of padel results, Claude reads it (documents.py) and the code
checks it (schemas.check). Nothing is saved until the user clicks Save, and they can save the matches of
everyone on it or of one player. The user doesn't have to be one of them.
results_page.py does the work, and web/results.js draws the photo, the form and the saved results.
"""
import base64
import datetime
from pathlib import Path

import streamlit as st

from padelbuddy import config, documents, llm, names, results_page, schemas, store, tools, tracing
from web import draw, visitor

if not config.API_KEY:
    st.title("Results")
    st.error("No API key: set ANTHROPIC_API_KEY in .env, or in the app's secrets when it is online.")
    st.stop()
tracing.setup()


def saved_note(words):
    """Returns the message after saving. A match that was already there is not saved twice."""
    added = len(results.all_results()) - len(rows)
    return words.format(added) if added else "These matches were already saved. Nothing was added."


# What the user is doing. We keep it when they open another page.
page = st.session_state.setdefault("results", {
    "file": None,  # the photo or PDF, with its name, media type and content (a data URL)
    "photo": None,  # what was read from it, a schemas.ResultsPhoto
    "reading": False, "name": None,  # whose matches to save: a name on the photo, or EVERYONE
    "who": None,  # whose saved results are shown
    "editing": None, "deleting": None,  # the id of a saved result
    "visit": [],  # the ids of the results saved in this visit, which can be corrected and deleted
    "note": None, "problems": []})
account = visitor.account()
owner = account["player"] if account else None  # we don't use the player chosen in Profile without an account
results, today = store.make_results(), datetime.date.today()
rows = results.all_results()
saved_names = sorted({row["player"] for row in rows})
with draw.loading("Reading the games..."):  # only the first time, because data.py keeps the tables
    players = [row["player"] for row in tools.run_tool("list_players", {}, None).get("players", [])]
if page["who"] not in saved_names:
    page["who"] = st.session_state.get("me") if st.session_state.get("me") in saved_names else None

photo = page["photo"]
read = photo and {
    "kind": photo.kind, "event": photo.event, "date": str(photo.date or today),
    "order": photo.order_to_ai,  # an order to the AI written in the file, we show it but never follow it
    "problems": schemas.check_photo(photo, today), "names": results_page.names_on(photo),
    "matches": results_page.all_matches(photo) if page["name"] == results_page.EVERYONE
    else results_page.my_matches(photo, page["name"]) if page["name"] else []}
draw.full_window()
result = draw.draw("results", {
    "file": page["file"], "photo": read, "busy": page["reading"], "name": page["name"],
    "me": st.session_state.get("me"), "owner": owner, "today": str(today), "players": players,
    "new_players": [name for name in saved_names if name not in players], "saved_names": saved_names,
    "who": page["who"], "saved": [row for row in reversed(rows) if row["player"] == page["who"]],
    "visit": page["visit"], "editing": page["editing"], "deleting": page["deleting"], "note": page["note"],
    "problems": page["problems"],
    "example": "" if page["file"] else draw.example(),  # the photo of a sheet, until the user chooses theirs
    "cartoon": draw.cartoon() if photo and photo.kind == "not results" else ""}, key="results_page")

if action := result.act:
    page.update(note=None, problems=[])
    match action["do"]:
        case "read":
            if problem := documents.file_problem(action["file"]):
                page["problems"] = [problem]
            else:
                page.update(file=action["file"], photo=None, name=None, reading=True)
        case "again":
            page.update(file=None, photo=None, name=None)
        case "name":
            page["name"] = action["name"]
        case "save" if photo and page["name"] == results_page.EVERYONE:
            page["problems"] = results_page.save_everyone(photo, action["date"], action["rows"],
                                                            page["visit"])
            if not page["problems"]:
                page.update(file=None, photo=None, name=None, who=None,
                            note=saved_note("Saved for everyone on the sheet. Choose a player below."))
        case "save" if photo and page["name"]:
            page["problems"] = results_page.save(
                photo, page["name"], action["player"], action["date"], action["rows"], page["visit"],
                taken=players + list(names.NAMES.values()) + saved_names if action["is_new"] else None)
            if not page["problems"]:
                page.update(file=None, photo=None, name=None, who=action["player"].strip(),
                            note=saved_note("{} saved. The coach can see them too."))
        case "who":
            page.update(who=action["who"], editing=None, deleting=None)
        case "edit":
            page.update(editing=action["id"] and int(action["id"]), deleting=None)
        case "correct":
            page["problems"] = results_page.correct(page["editing"], action["fields"], owner, page["visit"])
            if not page["problems"]:
                page.update(editing=None, who=names.code(action["fields"]["player"].strip()),
                            note="The result was changed, in every copy of this match that you can correct.")
        case "delete":  # this can't be undone, so the page asks first
            page.update(deleting=int(action["id"]), editing=None)
        case "answer":
            if action["yes"] and page["deleting"] is not None:
                page["problems"] = results_page.delete(page["deleting"], owner, page["visit"])
                page["note"] = None if page["problems"] else "The result was deleted."
            page["deleting"] = None
    st.rerun()

if page["reading"]:  # the photo is already on the screen, so now the AI reads it
    page["reading"] = False  # we change this first, so that a second run doesn't read it again
    try:
        media_type = documents.MEDIA_TYPES[Path(page["file"]["name"]).suffix.lower()]
        content = base64.b64decode(page["file"]["url"].split(",", 1)[1])
        page["photo"] = documents.read_results(content, media_type)
        page["name"] = results_page.EVERYONE  # until the user chooses only one player
    except Exception as error:  # the page stays open and shows what went wrong
        page.update(file=None, problems=["The file could not be read. " + llm.explain(error)])
    st.rerun()
