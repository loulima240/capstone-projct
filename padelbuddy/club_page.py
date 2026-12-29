"""
The Club page: players find a fourth, say when they can play and talk (web/club.js draws it).
Everybody with an account writes here, so what arrives from the page is checked with Pydantic before it is
saved, and every rule (who may cancel a game, who may read its chat) is here and not in the page.
"""
import datetime
import json
import sys
from functools import cache
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, ValidationError, field_validator

from padelbuddy import features, friends, names, store

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
PARTS = ("morning", "afternoon", "evening")
SLOTS = [f"{day} {part}" for day in DAYS for part in PARTS]
MESSAGES = 200  # the last ones of each room are enough for the page
MAX_GAMES = 5  # open games of one player at a time
MAX_A_MINUTE = 10  # messages of one player in one room
EVERYONE = 0  # the room of the whole club; the other rooms have the id of their game


def text(least, most):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=least, max_length=most)]


# ---------------------------------------------------------------- what the page may send

class Card(BaseModel):
    side: Literal["left", "right", "both"]
    mood: Literal["friendly", "competitive", "training"]
    about: text(0, 140)
    free: list[Literal[tuple(SLOTS)]] = Field(max_length=len(SLOTS))


class FirstCard(BaseModel):
    """What the first steps of a new account ask. What the person leaves out is not saved."""
    side: Literal["left", "right", "both"] | None = None
    mood: Literal["friendly", "competitive", "training"] | None = None
    free: list[Literal[tuple(SLOTS)]] = Field(max_length=len(SLOTS))


class OpenGame(BaseModel):
    day: datetime.date
    time: datetime.time
    place: text(2, 60)
    note: text(0, 140)
    mood: Literal["friendly", "competitive", "training"]
    seat: Literal[0, 1]  # the host is in the first pair: 0 plays the left side, 1 the right

    @field_validator("day")
    @classmethod
    def soon(cls, day):
        if not 0 <= (day - datetime.date.today()).days <= 60:
            raise ValueError("choose a day in the next two months")
        return day


class Seat(BaseModel):
    id: int
    seat: Literal[0, 1, 2, 3]


class Row(BaseModel):
    id: int


class Friend(BaseModel):
    player: text(1, 40)


class Message(BaseModel):
    room: int
    text: text(1, 400)


# ---------------------------------------------------------------- what the games data says of a player

@cache
def seasons():
    """Per player: the side they play most and the share of points they win."""
    seats = features.table("jogadores").groupby("jogador")
    return seats.agg(side=("lado", lambda sides: sides.mode()[0]), level=("pct_pontos", "mean"))


def level(player):
    """None for a new player, who has no games recorded."""
    return round(float(seasons()["level"][player]), 1) if player in seasons().index else None


def games_together(player):
    """How many games the player had with each partner."""
    seats = features.table("jogadores")[["relatorio", "equipa", "jogador"]]
    pairs = seats[seats["jogador"] == player].merge(seats, on=["relatorio", "equipa"], suffixes=("", "_2"))
    return pairs["jogador_2"].value_counts().to_dict()


def card(player, saved):
    """The player's card: what they saved, or the side of their games until they save one."""
    side = seasons()["side"][player] if player in seasons().index else "both"
    return {"player": player, "side": side, "mood": "friendly", "about": "", "free": [],
            **saved.get(player, {}), "level": level(player)}


def suggestions(player, saved, wanted=None, count=6):
    """Who the player could play with: free at the same time. First who plays the other side, then who
    shares more times, then who has the closest level. wanted: the times to look at, if the player asked
    for some."""
    me, together, found = card(player, saved), games_together(player), []
    times = [slot for slot in wanted or SLOTS if slot in me["free"]]
    if wanted and len(wanted) < len(SLOTS):
        times = wanted  # asking for a day says that the player is free then
    for other in saved:
        them = card(other, saved)
        shared = [slot for slot in times if slot in them["free"]]
        if other == player or not shared:
            continue
        other_side = "both" in (me["side"], them["side"]) or me["side"] != them["side"]
        gap = abs(me["level"] - them["level"]) if me["level"] and them["level"] else None
        order = (not other_side, -len(shared), gap if gap is not None else 99)
        found.append((order, {**them, "shared": shared, "other_side": other_side, "gap": gap,
                              "together": int(together.get(other, 0))}))
    return [row for _, row in sorted(found, key=lambda pair: pair[0])[:count]]


def even_pairs(seats):
    """The split of four players where the two pairs win the most similar share of points in the season."""
    levels = [level(player) for player in seats if player]
    if len(levels) < 4 or None in levels:
        return None
    splits = [(0, 1, 2, 3), (0, 2, 1, 3), (0, 3, 1, 2)]
    a, b, c, d = min(splits, key=lambda s: abs(levels[s[0]] + levels[s[1]] - levels[s[2]] - levels[s[3]]))
    return [[seats[a], seats[b]], [seats[c], seats[d]]]


# ---------------------------------------------------------------- the page

def friends_of(player, saved):
    """The cards of the player's friends, with the times that suit both. First who is online."""
    mine, found = card(player, saved)["free"], []
    for friend, online in friends.of(player).items():
        them = card(friend, saved)
        shared = [slot for slot in SLOTS if slot in mine and slot in them["free"]]
        found.append({"player": friend, "side": them["side"], "mood": them["mood"], "shared": shared,
                      "online": online})
    return sorted(found, key=lambda f: (not f["online"], names.simple(names.name(f["player"]))))


def slot_of(game):
    """The time of the week of an open game: Thu evening."""
    part = "morning" if game["time"] < "13:00" else "afternoon" if game["time"] < "18:00" else "evening"
    return f"{DAYS[datetime.date.fromisoformat(game['day']).weekday()]} {part}"


def open_games(club):
    today = str(datetime.date.today())
    return sorted((g for g in club.games() if g["day"] >= today), key=lambda g: (g["day"], g["time"]))


def page_data(me):
    club = store.make_club()
    saved = {person["player"]: person for person in club.people()}
    games = open_games(club)
    rooms = {EVERYONE} | {game["id"] for game in games if me and me in game["seats"]}
    others = [slot for player, person in saved.items() if player != me for slot in person.get("free", [])]
    return {
        "me": card(me, saved) if me else None,
        "games": [{**game, "even": even_pairs(game["seats"])} for game in games],
        "suggestions": suggestions(me, saved) if me else [],
        "free": {slot: others.count(slot) for slot in SLOTS},  # how many of the others are free
        "messages": [m for room in rooms for m in club.messages(room, MESSAGES)],
        "friends": friends_of(me, saved) if me else [],
        "link": friends.link_code(me) if me else None,  # to invite people
        "today": str(datetime.date.today()),
    }


def act(me, action):
    """Does what the player asked for. Returns what is wrong, in words for the page, or None."""
    club = store.make_club()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        match action["do"]:
            case "card":
                club.save_person(me, Card(**fields).model_dump())
            case "start":
                club.save_person(me, FirstCard(**fields).model_dump(exclude_none=True))
            case "open":
                game = OpenGame(**fields)
                if len([g for g in open_games(club) if g["host"] == me]) >= MAX_GAMES:
                    return f"You already have {MAX_GAMES} open games. Cancel one to open another."
                seats = [None] * 4
                seats[game.seat] = me
                club.add("games", {"host": me, "day": str(game.day), "time": f"{game.time:%H:%M}",
                                   "place": game.place, "note": game.note, "mood": game.mood, "seats": seats})
            case "join":
                chosen = Seat(**fields)
                if not club.take_seat(chosen.id, chosen.seat, me):
                    return "Somebody took that seat first. Choose another one."
            case "leave":
                chosen = Seat(**fields)
                club.leave_seat(chosen.id, chosen.seat, me)
            case "cancel":
                club.delete_game(Row(**fields).id, me)
            case "say":
                message = Message(**fields)
                inside = [game["id"] for game in club.games() if me in game["seats"]]
                if message.room not in (EVERYONE, *inside):
                    return "Only the players of a game can write in its chat."
                now = datetime.datetime.now(datetime.UTC)
                minute_ago = (now - datetime.timedelta(minutes=1)).isoformat(timespec="seconds")
                recent = [m for m in club.messages(message.room, MESSAGES)
                          if m["player"] == me and m["at"] > minute_ago]
                if len(recent) >= MAX_A_MINUTE:
                    return "That is a lot of messages at once. Wait a minute and try again."
                club.add("messages", {"room": message.room, "player": me, "text": message.text,
                                      "at": now.isoformat(timespec="seconds")})
            case "unsay":
                club.delete_message(Row(**fields).id, me)
            case "unfriend":
                store.make_friends().delete(me, Friend(**fields).player)
    except ValidationError as error:
        problem = error.errors()[0]
        return f"Check the {problem['loc'][0]}: {problem['msg'].removeprefix('Value error, ')}."
    return None


def members():
    """The names of who entered here and has no games recorded."""
    return sorted(person["player"] for person in store.make_club().people()
                  if person["player"] not in names.NAMES)


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.club_page P52
    print(json.dumps(page_data(sys.argv[1]), indent=1))
