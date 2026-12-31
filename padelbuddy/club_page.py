"""
The Club page, where players find a fourth player, say when they can play and talk (web/club.js draws it).
Everybody with an account can write here, so we check what comes from the page with Pydantic before saving
it. All the rules, like who can cancel a game or read its chat, are here and not in the page.
"""
import datetime
import json
import sys
from functools import cache
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, StringConstraints, ValidationError, field_validator

from padelbuddy import features, friends, names, points, results_page, store

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
PARTS = ("morning", "afternoon", "evening")
SLOTS = [f"{day} {part}" for day in DAYS for part in PARTS]
MESSAGES = 200  # the page only shows the last ones of each room
MAX_GAMES = 5  # maximum open games of one player at a time
MAX_A_MINUTE = 10  # maximum messages of one player in one room
LASTS = datetime.timedelta(minutes=90)  # an open game stays in the list until it ends
ASKS = datetime.timedelta(days=14)  # after a game ends, how long we ask its players for the result
EVERYONE = 0  # the room of the whole club, the other rooms have the id of their game


def now():
    """Returns the time in Portugal, because the server can be in another time zone. The days and hours of
    the games have no zone, so we leave it out."""
    return datetime.datetime.now(ZoneInfo("Europe/Lisbon")).replace(tzinfo=None)


def text(least, most):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=least, max_length=most)]


# ---------------------------------------------------------------- what the page may send

class Card(BaseModel):
    side: Literal["left", "right", "both"]
    mood: Literal["friendly", "competitive", "training"]
    about: text(0, 140)
    free: list[Literal[tuple(SLOTS)]] = Field(max_length=len(SLOTS))


class FirstCard(BaseModel):
    """The answers to the first steps of a new account. If the person skips one, it is not saved."""
    side: Literal["left", "right", "both"] | None = None
    mood: Literal["friendly", "competitive", "training"] | None = None
    free: list[Literal[tuple(SLOTS)]] = Field(max_length=len(SLOTS))


class OpenGame(BaseModel):
    day: datetime.date
    time: datetime.time
    place: text(2, 60)
    note: text(0, 140)
    mood: Literal["friendly", "competitive", "training"]
    seat: Literal[0, 1]  # the host is in the first pair, 0 is the left side and 1 the right

    @field_validator("day")
    @classmethod
    def soon(cls, day):
        if not 0 <= (day - now().date()).days <= 60:
            raise ValueError("choose a day in the next two months")
        return day

    @field_validator("time")
    @classmethod
    def not_yet(cls, time, info):
        day = info.data.get("day")  # it is missing if the day itself was refused
        if day and datetime.datetime.combine(day, time) < now():
            raise ValueError("this hour has already passed")
        return time


class Seat(BaseModel):
    id: int
    seat: Literal[0, 1, 2, 3]


class Row(BaseModel):
    id: int


class Result(BaseModel):
    id: int
    partner: text(1, 40)  # the pairs may change on the court, so the player says who was with them
    score: text(3, 20)  # like 6-4 3-6 10-8, with the games of who writes first


class Friend(BaseModel):
    player: text(1, 40)


class Message(BaseModel):
    room: int
    text: text(1, 400)


# ---------------------------------------------------------------- what the games data says of a player

@cache
def seasons():
    """Returns, for each player, the side they play most and the share of points they win."""
    seats = features.table("jogadores").groupby("jogador")
    return seats.agg(side=("lado", lambda sides: sides.mode()[0]), level=("pct_pontos", "mean"))


def level(player):
    """Returns None for a new player, who has no recorded games."""
    return round(float(seasons()["level"][player]), 1) if player in seasons().index else None


def games_together(player):
    """Returns how many games the player had with each partner."""
    seats = features.table("jogadores")[["relatorio", "equipa", "jogador"]]
    pairs = seats[seats["jogador"] == player].merge(seats, on=["relatorio", "equipa"], suffixes=("", "_2"))
    return pairs["jogador_2"].value_counts().to_dict()


def card(player, saved):
    """Returns the player's card. Until they save one, we use the side of their games."""
    side = seasons()["side"][player] if player in seasons().index else "both"
    return {"player": player, "side": side, "mood": "friendly", "about": "", "free": [],
            **saved.get(player, {}), "level": level(player)}


def suggestions(player, saved, wanted=None, count=6):
    """Returns the players who are free at the same time as this one. The first ones play the other side,
    then come the ones with more times in common, and then the ones with the closest level. If the player
    asked for some times, they are in wanted."""
    me, together, found = card(player, saved), games_together(player), []
    times = [slot for slot in wanted or SLOTS if slot in me["free"]]
    if wanted and len(wanted) < len(SLOTS):
        times = wanted  # if they ask for a day, they are free then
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
    """Splits four players into the two pairs with the most similar share of points won in the season."""
    levels = [level(player) for player in seats if player]
    if len(levels) < 4 or None in levels:
        return None
    splits = [(0, 1, 2, 3), (0, 2, 1, 3), (0, 3, 1, 2)]
    a, b, c, d = min(splits, key=lambda s: abs(levels[s[0]] + levels[s[1]] - levels[s[2]] - levels[s[3]]))
    return [[seats[a], seats[b]], [seats[c], seats[d]]]


# ---------------------------------------------------------------- the page

def friends_of(player, saved):
    """Returns the cards of the player's friends, with the times that suit both. The ones online come
    first."""
    mine, found = card(player, saved)["free"], []
    for friend, online in friends.of(player).items():
        them = card(friend, saved)
        shared = [slot for slot in SLOTS if slot in mine and slot in them["free"]]
        found.append({"player": friend, "side": them["side"], "mood": them["mood"], "shared": shared,
                      "online": online})
    return sorted(found, key=lambda f: (not f["online"], names.simple(names.name(f["player"]))))


def slot_of(game):
    """Returns the time of the week of an open game, like Thu evening."""
    part = "morning" if game["time"] < "13:00" else "afternoon" if game["time"] < "18:00" else "evening"
    return f"{DAYS[datetime.date.fromisoformat(game['day']).weekday()]} {part}"


def ends(game):
    return datetime.datetime.fromisoformat(f"{game['day']} {game['time']}") + LASTS


def open_games(club):
    """Returns the games that have not ended, the next one first. During a game its players still see its
    chat."""
    return sorted([game for game in club.games() if ends(game) > now()], key=lambda g: (g["day"], g["time"]))


def played_games(club, me):
    """Returns the games of this player that ended in the last days, the newest first, to write the result
    or to see it. A game that never had four players is not here."""
    games = [game for game in club.games()
             if me in game["seats"] and None not in game["seats"] and ends(game) <= now() < ends(game) + ASKS]
    if not games:
        return []
    saved = {row["game"]: row["score"] for row in store.make_results().all_results()
             if row["player"] == me and "game" in row}
    # a game with a result that is no longer saved for this player was deleted by them in Results
    games = [{**game, "score": saved.get(game["id"])} for game in games
             if not game.get("result") or game["id"] in saved]
    return sorted(games, key=lambda g: (g["day"], g["time"]), reverse=True)


def page_data(me):
    club = store.make_club()
    saved = {person["player"]: person for person in club.people()}
    games = open_games(club)
    rooms = {EVERYONE} | {game["id"] for game in games if me and me in game["seats"]}
    others = [slot for player, person in saved.items() if player != me for slot in person.get("free", [])]
    return {
        "me": card(me, saved) if me else None,
        "games": [{**game, "even": even_pairs(game["seats"])} for game in games],
        "played": played_games(club, me) if me else [],
        "suggestions": suggestions(me, saved) if me else [],
        "free": {slot: others.count(slot) for slot in SLOTS},  # how many of the others are free
        "messages": [m for room in rooms for m in club.messages(room, MESSAGES)],
        "friends": friends_of(me, saved) if me else [],
        "link": friends.link_code(me) if me else None,  # to invite people
        "today": str(now().date()),
    }


def act(me, action):
    """Does what the player asked for. Returns a message for the page if something is wrong, or None."""
    club = store.make_club()
    fields = {key: value for key, value in action.items() if key != "do"}
    try:
        if action["do"] in ("join", "leave", "cancel"):
            if Row(**fields).id not in [game["id"] for game in open_games(club)]:
                return "This game is no longer open."  # who played does not change after the game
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
                row = club.add("games", {"host": me, "day": str(game.day), "time": f"{game.time:%H:%M}",
                                         "place": game.place, "note": game.note, "mood": game.mood,
                                         "seats": seats})
                points.opened_game(me, row["id"])
            case "join":
                chosen = Seat(**fields)
                if not club.take_seat(chosen.id, chosen.seat, me):
                    return "Somebody took that seat first. Choose another one."
                points.joined_game(me, chosen.id)
            case "leave":
                chosen = Seat(**fields)
                club.leave_seat(chosen.id, chosen.seat, me)
                points.left_game(me, chosen.id)
            case "cancel":
                chosen = Row(**fields)
                club.delete_game(chosen.id, me)
                points.left_game(me, chosen.id)
            case "result":
                written = Result(**fields)
                game = next((g for g in played_games(club, me) if g["id"] == written.id), None)
                if game is None or written.partner == me or written.partner not in game["seats"]:
                    return "Only the players of a game can write its result, after it ends."
                others = [player for player in game["seats"] if player not in (me, written.partner)]
                if problems := results_page.save_club_game(game, [me, written.partner, *others],
                                                           written.score):
                    return f"{problems[0][0].upper()}{problems[0][1:]}."
                points.wrote_result(me, game["id"])
            case "say":
                message = Message(**fields)
                inside = [game["id"] for game in club.games() if me in game["seats"]]
                if message.room not in (EVERYONE, *inside):
                    return "Only the players of a game can write in its chat."
                sent = datetime.datetime.now(datetime.UTC)
                minute_ago = (sent - datetime.timedelta(minutes=1)).isoformat(timespec="seconds")
                recent = [m for m in club.messages(message.room, MESSAGES)
                          if m["player"] == me and m["at"] > minute_ago]
                if len(recent) >= MAX_A_MINUTE:
                    return "That is a lot of messages at once. Wait a minute and try again."
                club.add("messages", {"room": message.room, "player": me, "text": message.text,
                                      "at": sent.isoformat(timespec="seconds")})
            case "unsay":
                club.delete_message(Row(**fields).id, me)
            case "unfriend":
                store.make_friends().delete(me, Friend(**fields).player)
    except ValidationError as error:
        problem = error.errors()[0]
        return f"Check the {problem['loc'][0]}: {problem['msg'].removeprefix('Value error, ')}."
    return None


def members():
    """Returns the names of the people who joined the Club and have no recorded games."""
    return sorted(person["player"] for person in store.make_club().people()
                  if person["player"] not in names.NAMES)


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.club_page P52
    print(json.dumps(page_data(sys.argv[1]), indent=1))
