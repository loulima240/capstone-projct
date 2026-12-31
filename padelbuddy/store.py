"""
Saves and reads the records of the app. The other modules don't know if they are in MongoDB or in files.

From Week 10 we use one MongoDB client per program, one module with the operations that the tools need,
and ids from a counter, so that they are never used twice. There is also a version that saves in files,
used when MONGODB_URI is not set, so the tests and a teammate without an account can work offline.
"""
import copy
import datetime
import json
from functools import cache

from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

from padelbuddy import config


@cache  # one client per program, because it keeps a pool of connections
def database():
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=5000)  # 5 s, the default is 30
    return client[config.MONGODB_DATABASE]


def next_id(db, name):
    """Returns a new id from a counter in the ids collection. $inc runs on the server in one step, so two
    users adding at the same time never get the same number."""
    counter = db["ids"].find_one_and_update({"_id": name}, {"$inc": {"next": 1}}, upsert=True,
                                            return_document=ReturnDocument.AFTER)
    return counter["next"]


class JsonFile:
    """What the File classes below have in common, which is to read and write one JSON file. Each class has
    the name of its file, and in EMPTY what it returns while the file doesn't exist."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / self.NAME

    def read(self):
        if not self.path.exists():
            return copy.deepcopy(self.EMPTY)  # a copy, because the methods change what they read
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"{self.path.name} is not valid JSON ({error}). Fix it, or delete it "
                             "to start again with nothing saved.") from None

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")  # dates as text

    def add_row(self, kind, fields):
        """Saves a row with the next id in the list called kind, and returns it."""
        data = self.read()
        row = {"id": data["next_id"], **fields}
        self.write({**data, "next_id": row["id"] + 1, kind: data[kind] + [row]})
        return row


class FileGoals(JsonFile):
    """The training goals in data/goals.json."""

    NAME = "goals.json"
    EMPTY = {"next_id": 1, "goals": []}

    def all_goals(self):
        return self.read()["goals"]

    def get_goal(self, goal_id):
        return next((g for g in self.all_goals() if g["id"] == goal_id), None)

    def add_goal(self, fields):
        return self.add_row("goals", fields)

    def delete_goal(self, goal_id):
        data = self.read()
        self.write({**data, "goals": [g for g in data["goals"] if g["id"] != goal_id]})

    def rename(self, old, new):
        """Gives the goals of the player `old` to `new`."""
        data = self.read()
        goals = [{**g, "player": new} if g["player"] == old else g for g in data["goals"]]
        self.write({**data, "goals": goals})


class VisitGoals(FileGoals):
    """The goals of somebody without an account. They are only in memory, so they go when the visit ends."""

    def __init__(self):
        self.data = copy.deepcopy(self.EMPTY)

    def read(self):
        return copy.deepcopy(self.data)

    def write(self, data):
        self.data = data


class MongoGoals:
    """The training goals in the goals collection, with ids from a counter in the ids collection."""

    def __init__(self, db):
        self.db, self.goals = db, db["goals"]

    def all_goals(self):
        return list(self.goals.find({}, {"_id": 0}).sort("id"))

    def get_goal(self, goal_id):
        return self.goals.find_one({"id": goal_id}, {"_id": 0})

    def add_goal(self, fields):
        row = {"id": next_id(self.db, "goals"), **fields}
        self.goals.insert_one(dict(row))  # we insert a copy, so the row we return has no _id
        return row

    def delete_goal(self, goal_id):
        self.goals.delete_one({"id": goal_id})

    def rename(self, old, new):
        self.goals.update_many({"player": old}, {"$set": {"player": new}})


class FileResults(JsonFile):
    """The results read from photos or written after a Club game, in data/results.json. They are not mixed
    with the games data because they only have the score, with no shot or movement stats."""

    NAME = "results.json"
    EMPTY = {"next_id": 1, "results": []}

    def all_results(self):
        return self.read()["results"]

    def add_result(self, fields):
        return self.add_row("results", fields)

    def update_result(self, result_id, fields):
        data = self.read()
        data["results"] = [{**r, **fields} if r["id"] == result_id else r for r in data["results"]]
        self.write(data)

    def delete_result(self, result_id):
        data = self.read()
        data["results"] = [r for r in data["results"] if r["id"] != result_id]
        self.write(data)

    def rename(self, old, new):
        """Gives the results of the player `old` to `new`. The names read from the photo don't change."""
        data = self.read()
        data["results"] = [{**r, "player": new} if r["player"] == old else r for r in data["results"]]
        self.write(data)


class MongoResults:
    """The results read from photos, in the results collection, with ids from the same counter
    collection."""

    def __init__(self, db):
        self.db, self.results = db, db["results"]

    def all_results(self):
        return list(self.results.find({}, {"_id": 0}).sort("id"))

    def add_result(self, fields):
        row = {"id": next_id(self.db, "results"), **fields}
        self.results.insert_one(dict(row))
        return row

    def update_result(self, result_id, fields):
        self.results.update_one({"id": result_id}, {"$set": fields})

    def delete_result(self, result_id):
        self.results.delete_one({"id": result_id})

    def rename(self, old, new):
        self.results.update_many({"player": old}, {"$set": {"player": new}})


class FileClub(JsonFile):
    """What the Club page saves, in data/club.json. It has each player's card, the open games and the
    messages."""

    NAME = "club.json"
    EMPTY = {"next_id": 1, "people": [], "games": [], "messages": []}

    def people(self):
        return self.read()["people"]

    def save_person(self, player, fields):
        data = self.read()
        before = next((p for p in data["people"] if p["player"] == player), {})
        others = [p for p in data["people"] if p["player"] != player]
        self.write({**data, "people": others + [{**before, "player": player, **fields}]})

    def games(self):
        return self.read()["games"]

    def messages(self, room, count):
        """Returns the last messages of a room, oldest first."""
        return [m for m in self.read()["messages"] if m["room"] == room][-count:]

    def add(self, kind, fields):  # kind is "games" or "messages"
        return self.add_row(kind, fields)

    def take_seat(self, game_id, seat, player):
        """Returns False if somebody took the seat first, or if the player already has one."""
        data = self.read()
        game = next((g for g in data["games"] if g["id"] == game_id), None)
        if game is None or game["seats"][seat] is not None or player in game["seats"]:
            return False
        game["seats"][seat] = player
        self.write(data)
        return True

    def leave_seat(self, game_id, seat, player):
        data = self.read()
        for game in data["games"]:
            if game["id"] == game_id and game["seats"][seat] == player:
                game["seats"][seat] = None
        self.write(data)

    def finish_game(self, game_id, seats):
        """Marks that the game has its result, with the pairs that really played. Returns False if somebody
        did it first."""
        data = self.read()
        game = next((g for g in data["games"] if g["id"] == game_id), None)
        if game is None or game.get("result"):
            return False
        game.update(result=True, seats=seats)
        self.write(data)
        return True

    def delete_game(self, game_id, host):
        """Deletes the game and its messages. Only the host can do it."""
        data = self.read()
        if any(g["id"] == game_id and g["host"] == host for g in data["games"]):
            data["games"] = [g for g in data["games"] if g["id"] != game_id]
            data["messages"] = [m for m in data["messages"] if m["room"] != game_id]
            self.write(data)

    def delete_message(self, message_id, player):
        data = self.read()
        data["messages"] = [m for m in data["messages"] if (m["id"], m["player"]) != (message_id, player)]
        self.write(data)

    def rename(self, old, new):
        """Gives everything that the player `old` has here to `new`."""
        data = self.read()
        data["people"] = [p for p in data["people"] if p["player"] != new]
        for row in data["people"] + data["messages"]:
            if row["player"] == old:
                row["player"] = new
        for game in data["games"]:
            game["host"] = new if game["host"] == old else game["host"]
            game["seats"] = [new if player == old else player for player in game["seats"]]
        self.write(data)

    def remove(self, player):
        """Deletes the player's card, messages and seats, and the games they opened, with their chats."""
        for game in self.games():
            self.delete_game(game["id"], player)
        data = self.read()
        data["people"] = [p for p in data["people"] if p["player"] != player]
        data["messages"] = [m for m in data["messages"] if m["player"] != player]
        for game in data["games"]:
            game["seats"] = [None if seated == player else seated for seated in game["seats"]]
        self.write(data)


class MongoClub:
    """The same, in the collections club_people, club_games and club_messages. Many people use the page at
    the same time, so each change is a single operation, and its filter checks that the change is still
    possible."""

    def __init__(self, db):
        self.db = db

    def people(self):
        return list(self.db["club_people"].find({}, {"_id": 0}))

    def save_person(self, player, fields):
        self.db["club_people"].update_one({"player": player}, {"$set": fields}, upsert=True)

    def games(self):
        return list(self.db["club_games"].find({}, {"_id": 0}).sort("id"))

    def messages(self, room, count):
        found = self.db["club_messages"].find({"room": room}, {"_id": 0})
        return list(found.sort("id", -1).limit(count))[::-1]

    def add(self, kind, fields):
        row = {"id": next_id(self.db, "club"), **fields}
        self.db[f"club_{kind}"].insert_one(dict(row))
        return row

    def take_seat(self, game_id, seat, player):
        # if two people click the same seat, only the first one finds it empty
        free = {"id": game_id, f"seats.{seat}": None, "seats": {"$ne": player}}
        return self.db["club_games"].update_one(free, {"$set": {f"seats.{seat}": player}}).modified_count == 1

    def leave_seat(self, game_id, seat, player):
        self.db["club_games"].update_one({"id": game_id, f"seats.{seat}": player},
                                         {"$set": {f"seats.{seat}": None}})

    def finish_game(self, game_id, seats):
        # if two players save at the same time, only the first one finds the game without a result
        waiting = {"id": game_id, "result": None}
        return self.db["club_games"].update_one(
            waiting, {"$set": {"result": True, "seats": seats}}).modified_count == 1

    def delete_game(self, game_id, host):
        if self.db["club_games"].delete_one({"id": game_id, "host": host}).deleted_count:
            self.db["club_messages"].delete_many({"room": game_id})

    def delete_message(self, message_id, player):
        self.db["club_messages"].delete_one({"id": message_id, "player": player})

    def rename(self, old, new):
        self.db["club_people"].delete_many({"player": new})
        self.db["club_people"].update_many({"player": old}, {"$set": {"player": new}})
        self.db["club_messages"].update_many({"player": old}, {"$set": {"player": new}})
        self.db["club_games"].update_many({"host": old}, {"$set": {"host": new}})
        self.db["club_games"].update_many({"seats": old}, {"$set": {"seats.$": new}})  # $ is the seat found

    def remove(self, player):
        for game in self.db["club_games"].find({"host": player}):
            self.delete_game(game["id"], player)
        self.db["club_people"].delete_many({"player": player})
        self.db["club_messages"].delete_many({"player": player})
        self.db["club_games"].update_many({"seats": player}, {"$set": {"seats.$": None}})


class FileAccounts(JsonFile):
    """The accounts and who is signed in, in data/accounts.json. Two accounts can't have the same email or
    the same player."""

    NAME = "accounts.json"
    EMPTY = {"accounts": [], "sessions": []}

    def read(self):
        data = super().read()  # the dates are text in the file, and we turn them back into dates
        for row in data["accounts"] + data["sessions"]:
            for key in {"wrong_at", "until", "terms_at"} & row.keys():
                row[key] = datetime.datetime.fromisoformat(row[key])
        return data

    def by_email(self, email):
        return next((a for a in self.read()["accounts"] if a["email"] == email), None)

    def players(self):
        return [a["player"] for a in self.read()["accounts"]]

    def names(self):
        return [a["name"] for a in self.read()["accounts"]]

    def add(self, account):
        data = self.read()
        if any(account["email"] == a["email"] or account["player"] == a["player"] for a in data["accounts"]):
            return False
        data["accounts"].append(account)
        self.write(data)
        return True

    def change(self, email, fields):
        """Returns False if the new player already has another account."""
        data = self.read()
        if any(a["player"] == fields.get("player") and a["email"] != email for a in data["accounts"]):
            return False
        data["accounts"] = [{**a, **fields} if a["email"] == email else a for a in data["accounts"]]
        self.write(data)
        return True

    def count_wrong(self, email, at):
        self.change(email, {"wrong": self.by_email(email)["wrong"] + 1, "wrong_at": at})

    def add_session(self, session):
        data = self.read()
        data["sessions"].append(session)
        self.write(data)

    def session(self, token):
        return next((s for s in self.read()["sessions"] if s["token"] == token), None)

    def end_session(self, token):
        data = self.read()
        data["sessions"] = [s for s in data["sessions"] if s["token"] != token]
        self.write(data)

    def end_sessions(self, email):
        data = self.read()
        data["sessions"] = [s for s in data["sessions"] if s["email"] != email]
        self.write(data)

    def delete(self, email):
        """Deletes the account and signs it out everywhere."""
        self.end_sessions(email)
        data = self.read()
        data["accounts"] = [a for a in data["accounts"] if a["email"] != email]
        self.write(data)


class MongoAccounts:
    """The same, in the collections accounts and sessions. The unique indexes refuse a second account with
    the same email or player, even when two people sign up at the same time."""

    def __init__(self, db):
        self.accounts, self.sessions = db["accounts"], db["sessions"]

    def prepare(self):
        self.accounts.create_index("email", unique=True)
        self.accounts.create_index("player", unique=True)
        self.sessions.create_index("token", unique=True)
        self.sessions.create_index("until", expireAfterSeconds=0)  # MongoDB deletes the old ones by itself

    def by_email(self, email):
        return self.accounts.find_one({"email": email}, {"_id": 0})

    def players(self):
        return self.accounts.distinct("player")

    def names(self):
        return self.accounts.distinct("name")

    def add(self, account):
        try:
            self.accounts.insert_one(dict(account))
        except DuplicateKeyError:
            return False
        return True

    def change(self, email, fields):
        try:
            self.accounts.update_one({"email": email}, {"$set": fields})
        except DuplicateKeyError:
            return False
        return True

    def count_wrong(self, email, at):
        self.accounts.update_one({"email": email}, {"$inc": {"wrong": 1}, "$set": {"wrong_at": at}})

    def add_session(self, session):
        self.sessions.insert_one(dict(session))

    def session(self, token):
        return self.sessions.find_one({"token": token}, {"_id": 0})

    def end_session(self, token):
        self.sessions.delete_one({"token": token})

    def end_sessions(self, email):
        self.sessions.delete_many({"email": email})

    def delete(self, email):
        self.accounts.delete_one({"email": email})
        self.end_sessions(email)


@cache  # the indexes are only created once per program
def mongo_accounts():
    accounts = MongoAccounts(database())
    accounts.prepare()
    return accounts


class FileFriends(JsonFile):
    """Who is a friend of whom, the links to invite people and when each player was last here, in
    data/friends.json."""

    NAME = "friends.json"
    EMPTY = {"friends": [], "links": [], "seen": {}}

    def read(self):
        data = super().read()  # the dates are text in the file, and we turn them back into dates
        for link in data["links"]:
            link["until"] = datetime.datetime.fromisoformat(link["until"])
        data["seen"] = {p: datetime.datetime.fromisoformat(at) for p, at in data["seen"].items()}
        return data

    def friends(self, player):
        pairs = [pair for pair in self.read()["friends"] if player in pair]
        return sorted({friend for pair in pairs for friend in pair} - {player})

    def add(self, player, friend):
        data = self.read()
        if friend not in self.friends(player):
            data["friends"].append([player, friend])
            self.write(data)

    def delete(self, player, friend):
        data = self.read()
        data["friends"] = [pair for pair in data["friends"] if set(pair) != {player, friend}]
        self.write(data)

    def see(self, player, at):
        data = self.read()
        data["seen"][player] = at
        self.write(data)

    def forget(self, player):
        """The player signed out, so they are not online any more."""
        data = self.read()
        data["seen"].pop(player, None)
        self.write(data)

    def seen(self, players):
        return {player: at for player, at in self.read()["seen"].items() if player in players}

    def add_link(self, link):
        data = self.read()
        data["links"].append(link)
        self.write(data)

    def link(self, code):
        return next((link for link in self.read()["links"] if link["code"] == code), None)

    def newest_link(self, player, after):
        """Returns the code of a link of the player that still works after this time, or None."""
        links = [link for link in self.read()["links"] if link["player"] == player and link["until"] > after]
        return links[-1]["code"] if links else None

    def rename(self, old, new):
        """Gives the friends and the links of the player `old` to `new`."""
        data = self.read()
        data["friends"] = [[new if player == old else player for player in pair] for pair in data["friends"]]
        data["links"] = [{**k, "player": new} if k["player"] == old else k for k in data["links"]]
        data["seen"].pop(old, None)
        self.write(data)

    def remove(self, player):
        data = self.read()
        data["friends"] = [pair for pair in data["friends"] if player not in pair]
        data["links"] = [link for link in data["links"] if link["player"] != player]
        data["seen"].pop(player, None)
        self.write(data)


class MongoFriends:
    """The same, in the collections club_friends, club_links and club_seen."""

    def __init__(self, db):
        self.pairs, self.links, self.last = db["club_friends"], db["club_links"], db["club_seen"]

    def prepare(self):
        self.links.create_index("code", unique=True)
        self.links.create_index("until", expireAfterSeconds=0)  # MongoDB deletes the old ones by itself

    def friends(self, player):
        found = {friend for pair in self.pairs.find({"players": player}) for friend in pair["players"]}
        return sorted(found - {player})

    def add(self, player, friend):
        # Two clicks at the same time could add the pair twice. That is fine, because friends() counts it
        # once and delete() removes them all.
        if friend not in self.friends(player):
            self.pairs.insert_one({"players": [player, friend]})

    def delete(self, player, friend):
        self.pairs.delete_many({"players": {"$all": [player, friend]}})

    def see(self, player, at):
        self.last.update_one({"player": player}, {"$set": {"at": at}}, upsert=True)

    def forget(self, player):
        self.last.delete_many({"player": player})

    def seen(self, players):
        return {row["player"]: row["at"] for row in self.last.find({"player": {"$in": players}})}

    def add_link(self, link):
        self.links.insert_one(dict(link))

    def link(self, code):
        return self.links.find_one({"code": code}, {"_id": 0})

    def newest_link(self, player, after):
        link = self.links.find_one({"player": player, "until": {"$gt": after}}, sort=[("until", -1)])
        return link["code"] if link else None

    def rename(self, old, new):
        self.pairs.update_many({"players": old}, {"$set": {"players.$": new}})
        self.links.update_many({"player": old}, {"$set": {"player": new}})
        self.forget(old)

    def remove(self, player):
        self.pairs.delete_many({"players": player})
        self.links.delete_many({"player": player})
        self.forget(player)


@cache  # the indexes are only created once per program
def mongo_friends():
    friends = MongoFriends(database())
    friends.prepare()
    return friends


class FileFeedback(JsonFile):
    """What people report about the site, in data/feedback.json."""

    NAME = "feedback.json"
    EMPTY = []

    def all(self):
        """Returns all the reports, oldest first."""
        return self.read()

    def add(self, report):
        self.write(self.all() + [report])


class MongoFeedback:
    """The same, in the feedback collection."""

    def __init__(self, db):
        self.feedback = db["feedback"]

    def all(self):
        return list(self.feedback.find({}, {"_id": 0}).sort("at"))

    def add(self, report):
        self.feedback.insert_one(dict(report))


class FileMine(JsonFile):
    """What a person keeps only for themselves. FilePlans and FileChats have the same operations, and each
    one asks for the player, so nobody can read or delete what belongs to another player."""

    EMPTY = {"next_id": 1, "rows": []}

    def all(self, player):
        """Returns the rows of one player, oldest first."""
        return [row for row in self.read()["rows"] if row["player"] == player]

    def get(self, row_id, player):
        return next((row for row in self.all(player) if row["id"] == row_id), None)

    def delete(self, row_id, player):
        data = self.read()
        data["rows"] = [row for row in data["rows"] if (row["id"], row["player"]) != (row_id, player)]
        self.write(data)

    def rename(self, old, new):
        data = self.read()
        data["rows"] = [{**row, "player": new} if row["player"] == old else row for row in data["rows"]]
        self.write(data)

    def remove(self, player):
        """Deletes everything of one player."""
        data = self.read()
        data["rows"] = [row for row in data["rows"] if row["player"] != player]
        self.write(data)


class MongoMine:
    """The same, in one collection. Each class has its name in NAME."""

    def __init__(self, db):
        self.db, self.rows = db, db[self.NAME]

    def all(self, player):
        return list(self.rows.find({"player": player}, {"_id": 0}).sort("_id"))

    def get(self, row_id, player):
        return self.rows.find_one({"id": row_id, "player": player}, {"_id": 0})

    def delete(self, row_id, player):
        self.rows.delete_one({"id": row_id, "player": player})

    def rename(self, old, new):
        self.rows.update_many({"player": old}, {"$set": {"player": new}})

    def remove(self, player):
        self.rows.delete_many({"player": player})


class FilePlans(FileMine):
    """The game plans, in data/plans.json."""

    NAME = "plans.json"

    def add(self, fields):
        return self.add_row("rows", fields)


class MongoPlans(MongoMine):
    """The game plans, in the plans collection."""

    NAME = "plans"

    def add(self, fields):
        row = {"id": next_id(self.db, "plans"), **fields}
        self.rows.insert_one(dict(row))
        return row


class FileChats(FileMine):
    """The conversations with the coach, in data/chats.json. The id comes from the page, and it is the same
    one that the conversation has in the traces."""

    NAME = "chats.json"

    def save(self, chat):
        """Saves a new conversation, or replaces what we had of it."""
        self.delete(chat["id"], chat["player"])
        data = self.read()
        self.write({**data, "rows": data["rows"] + [chat]})

    def titles(self, player):
        """Returns the conversations of one player without the messages, for the list on the page."""
        return [{name: value for name, value in row.items() if name != "messages"}
                for row in self.all(player)]


class MongoChats(MongoMine):
    """The conversations with the coach, in the chats collection."""

    NAME = "chats"

    def save(self, chat):
        self.rows.replace_one({"id": chat["id"], "player": chat["player"]}, dict(chat), upsert=True)

    def titles(self, player):
        return list(self.rows.find({"player": player}, {"_id": 0, "messages": 0}))


def make_plans():
    return MongoPlans(database()) if config.MONGODB_URI else FilePlans()


def make_chats():
    return MongoChats(database()) if config.MONGODB_URI else FileChats()


class FilePoints(JsonFile):
    """The points that each player won and used, in data/points.json. A player can't have two rows with the
    same `what`, so nothing gives points twice."""

    NAME = "points.json"
    EMPTY = []

    def rows(self, player):
        """Returns the rows of one player, oldest first."""
        return [row for row in self.read() if row["player"] == player]

    def add(self, row):
        """Returns False if the player already has a row with this `what`."""
        if any(row["what"] == old["what"] for old in self.rows(row["player"])):
            return False
        self.write(self.read() + [row])
        return True

    def delete(self, player, what):
        self.write([row for row in self.read() if (row["player"], row["what"]) != (player, what)])

    def take_back(self, player, game):
        """Deletes what the player won with one game of the Club."""
        self.write([row for row in self.read() if (row["player"], row.get("game")) != (player, game)])

    def rename(self, old, new):
        self.write([{**row, "player": new} if row["player"] == old else row for row in self.read()])

    def remove(self, player):
        self.write([row for row in self.read() if row["player"] != player])


class MongoPoints:
    """The same, in the points collection. The unique index refuses the second row, even when two tabs send
    the same thing at the same time."""

    def __init__(self, db):
        self.points = db["points"]

    def prepare(self):
        self.points.create_index([("player", 1), ("what", 1)], unique=True)

    def rows(self, player):
        return list(self.points.find({"player": player}, {"_id": 0}).sort("_id"))

    def add(self, row):
        try:
            self.points.insert_one(dict(row))
        except DuplicateKeyError:
            return False
        return True

    def delete(self, player, what):
        self.points.delete_one({"player": player, "what": what})

    def take_back(self, player, game):
        self.points.delete_many({"player": player, "game": game})

    def rename(self, old, new):
        self.points.update_many({"player": old}, {"$set": {"player": new}})

    def remove(self, player):
        self.points.delete_many({"player": player})


@cache  # the index is only created once per program
def mongo_points():
    points = MongoPoints(database())
    points.prepare()
    return points


def make_points():
    return mongo_points() if config.MONGODB_URI else FilePoints()


def make_feedback():
    return MongoFeedback(database()) if config.MONGODB_URI else FileFeedback()


def make_friends():
    return mongo_friends() if config.MONGODB_URI else FileFriends()


def make_accounts():
    return mongo_accounts() if config.MONGODB_URI else FileAccounts()


def make_club():
    return MongoClub(database()) if config.MONGODB_URI else FileClub()


def make_results():
    return MongoResults(database()) if config.MONGODB_URI else FileResults()


def make_goals():
    return MongoGoals(database()) if config.MONGODB_URI else FileGoals()


class OwnGoals:
    """The goals of one player, for the person who is signed in. The goals of the others are not found, so
    nobody can read or delete them."""

    def __init__(self, player):
        self.player, self.goals = player, make_goals()

    def all_goals(self):
        return [goal for goal in self.goals.all_goals() if goal["player"] == self.player]

    def get_goal(self, goal_id):
        return next((goal for goal in self.all_goals() if goal["id"] == goal_id), None)

    def add_goal(self, fields):
        return self.goals.add_goal({**fields, "player": self.player})

    def delete_goal(self, goal_id):
        if self.get_goal(goal_id):
            self.goals.delete_goal(goal_id)
