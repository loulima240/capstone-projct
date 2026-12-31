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

from padelbuddy import config, documents, events, llm, names, results_page, schemas, store, tools, tracing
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
    "tab": None, "event": [],  # tournament, league or match, and the results of the event that is open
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

found = events.make_events(rows)
in_events = {result_id for event in found for result_id in event["ids"]}
matches = [row for row in rows if row["id"] not in in_events]  # in no tournament and no league
if page["tab"] is None:  # we open where the user has results, or else where there are some
    kinds = [event["kind"] for event in found if page["who"] and any(
        row["player"] == page["who"] for row in rows if row["id"] in event["ids"])]
    kinds += ["match"] * any(row["player"] == page["who"] for row in matches)
    page["tab"] = (kinds + [event["kind"] for event in found] + ["match"])[0]
normal = events.join_copies(matches)[::-1]  # the last ones saved first
event = events.find(found, page["event"])
shown = [row for row in rows if row["id"] in event["ids"]] if event else matches  # who can be chosen
choices = sorted({row["player"] for row in shown})

photo = page["photo"]
read = photo and {
    "kind": photo.kind, "event": photo.event,
    "type": events.guess_kind(photo.event, [match.round for match in photo.matches]),
    "date": str(photo.date or today),
    "order": photo.order_to_ai,  # an order to the AI written in the file, we show it but never follow it
    "problems": schemas.check_photo(photo, today), "names": results_page.names_on(photo),
    "matches": results_page.all_matches(photo) if page["name"] == results_page.EVERYONE
    else results_page.my_matches(photo, page["name"]) if page["name"] else []}
draw.full_window()
result = draw.draw("results", {
    "file": page["file"], "photo": read, "busy": page["reading"], "name": page["name"],
    "me": st.session_state.get("me"), "owner": owner, "today": str(today), "players": players,
    "new_players": [name for name in saved_names if name not in players], "saved_names": saved_names,
    "who": page["who"] if page["who"] in choices else None, "choices": choices,
    "saved": [row for row in reversed(shown) if row["player"] == page["who"]],
    "tab": page["tab"], "events": [events.card(event) for event in found], "event": event,
    "matches": len(normal), "recent": normal[:12],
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
        case "save" if photo and page["name"] and action["type"] in events.KINDS:
            before, kind = len(page["visit"]), action["type"]
            named = photo.model_copy(update={"event": action["event"].strip() or None})
            if kind == "match":  # a normal match has no round, even if the photo says "Final"
                action["rows"] = [{**row, "round": ""} for row in action["rows"]]
            if page["name"] == results_page.EVERYONE:
                who, words = None, "Saved for everyone on the sheet."
                page["problems"] = results_page.save_everyone(named, action["date"], action["rows"],
                                                              page["visit"], kind)
            else:
                who, words = action["player"].strip(), "{} saved. The coach can see them too."
                taken = players + list(names.NAMES.values()) + saved_names if action["is_new"] else None
                page["problems"] = results_page.save(named, page["name"], who, action["date"],
                                                     action["rows"], page["visit"], taken, kind)
            if not page["problems"]:  # the tournament or the league opens, also if it was already saved
                same = [row["id"] for row in rows if (row["date"], row.get("event")) == (
                    action["date"], named.event)]
                page.update(file=None, photo=None, name=None, who=who, tab=kind,
                            event=page["visit"][before:] or same, note=saved_note(words))
        case "tab" if action["tab"] in events.KINDS:
            page.update(tab=action["tab"], event=[], editing=None, deleting=None)
        case "open":
            page.update(event=action["ids"], editing=None, deleting=None)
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
