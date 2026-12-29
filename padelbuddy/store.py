"""
Where the records live: the only module that knows.

Week 10: one MongoDB client per program, the four operations a tool needs behind one
module, ids from a counter so they are never reused, and a file store beside the
database store, chosen by whether MONGODB_URI is set, so the tests and a teammate
without an account still run offline.
"""
import datetime
import json
from functools import cache

from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

from padelbuddy import config


@cache  # one client per program: it keeps a pool of connections
def database():
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=5000)  # 5 s, not the default 30
    return client[config.MONGODB_DATABASE]


class FileGoals:
    """The training goals in data/goals.json."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "goals.json"

    def read(self):
        if not self.path.exists():
            return {"next_id": 1, "goals": []}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"{self.path.name} is not valid JSON ({error}). Fix it, or delete it "
                             "to start again with no goals.") from None

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def all_goals(self):
        return self.read()["goals"]

    def get_goal(self, goal_id):
        return next((g for g in self.all_goals() if g["id"] == goal_id), None)

    def add_goal(self, fields):
        data = self.read()
        row = {"id": data["next_id"], **fields}
        self.write({"next_id": row["id"] + 1, "goals": data["goals"] + [row]})
        return row

    def delete_goal(self, goal_id):
        data = self.read()
        self.write({**data, "goals": [g for g in data["goals"] if g["id"] != goal_id]})

    def rename(self, old, new):
        """The goals of the player `old` are now of `new`."""
        data = self.read()
        goals = [{**g, "player": new} if g["player"] == old else g for g in data["goals"]]
        self.write({**data, "goals": goals})


class MongoGoals:
    """The training goals in the goals collection, ids from a counter in the ids collection."""

    def __init__(self, db):
        self.goals, self.ids = db["goals"], db["ids"]

    def next_id(self):
        # $inc on the server, in one step: two users adding at once never get the same number.
        counter = self.ids.find_one_and_update({"_id": "goals"}, {"$inc": {"next": 1}}, upsert=True,
                                               return_document=ReturnDocument.AFTER)
        return counter["next"]

    def all_goals(self):
        return list(self.goals.find({}, {"_id": 0}).sort("id"))

    def get_goal(self, goal_id):
        return self.goals.find_one({"id": goal_id}, {"_id": 0})

    def add_goal(self, fields):
        row = {"id": self.next_id(), **fields}
        self.goals.insert_one(dict(row))  # a copy: the row returned has no _id
        return row

    def delete_goal(self, goal_id):
        self.goals.delete_one({"id": goal_id})

    def rename(self, old, new):
        self.goals.update_many({"player": old}, {"$set": {"player": new}})


class FileResults:
    """The results read from photos, in data/results.json. Kept apart from the games data:
    they have the score only, no shot or movement stats."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "results.json"

    def read(self):
        if not self.path.exists():
            return {"next_id": 1, "results": []}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def all_results(self):
        return self.read()["results"]

    def add_result(self, fields):
        data = self.read()
        row = {"id": data["next_id"], **fields}
        self.write({"next_id": row["id"] + 1, "results": data["results"] + [row]})
        return row

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def update_result(self, result_id, fields):
        data = self.read()
        data["results"] = [{**r, **fields} if r["id"] == result_id else r for r in data["results"]]
        self.write(data)

    def delete_result(self, result_id):
        data = self.read()
        data["results"] = [r for r in data["results"] if r["id"] != result_id]
        self.write(data)

    def rename(self, old, new):
        """The results of the player `old` are now of `new`. The names read from the photo stay."""
        data = self.read()
        data["results"] = [{**r, "player": new} if r["player"] == old else r for r in data["results"]]
        self.write(data)


class MongoResults:
    """The results read from photos, in the results collection, ids from the same counter collection."""

    def __init__(self, db):
        self.results, self.ids = db["results"], db["ids"]

    def all_results(self):
        return list(self.results.find({}, {"_id": 0}).sort("id"))

    def add_result(self, fields):
        counter = self.ids.find_one_and_update({"_id": "results"}, {"$inc": {"next": 1}}, upsert=True,
                                               return_document=ReturnDocument.AFTER)
        row = {"id": counter["next"], **fields}
        self.results.insert_one(dict(row))
        return row

    def update_result(self, result_id, fields):
        self.results.update_one({"id": result_id}, {"$set": fields})

    def delete_result(self, result_id):
        self.results.delete_one({"id": result_id})

    def rename(self, old, new):
        self.results.update_many({"player": old}, {"$set": {"player": new}})


class FileClub:
    """What the Club page keeps, in data/club.json: each player's card, the open games and the messages."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "club.json"

    def read(self):
        if not self.path.exists():
            return {"next_id": 1, "people": [], "games": [], "messages": []}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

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
        """The last ones of a room, oldest first."""
        return [m for m in self.read()["messages"] if m["room"] == room][-count:]

    def add(self, kind, fields):  # kind: "games" or "messages"
        data = self.read()
        row = {"id": data["next_id"], **fields}
        self.write({**data, "next_id": row["id"] + 1, kind: data[kind] + [row]})
        return row

    def take_seat(self, game_id, seat, player):
        """False if somebody took the seat first, or if the player already has one."""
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

    def delete_game(self, game_id, host):
        """The game goes with its messages. Only its host may do it."""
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
        """All that the player `old` has here is now of `new`."""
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
        """The player's card, messages and seats, and the games they opened, with their chats."""
        for game in self.games():
            self.delete_game(game["id"], player)
        data = self.read()
        data["people"] = [p for p in data["people"] if p["player"] != player]
        data["messages"] = [m for m in data["messages"] if m["player"] != player]
        for game in data["games"]:
            game["seats"] = [None if seated == player else seated for seated in game["seats"]]
        self.write(data)


class MongoClub:
    """The same in the collections club_people, club_games and club_messages. Many people use the page at
    once, so each change is one operation: the filter says what must still be true when it happens."""

    def __init__(self, db):
        self.db, self.ids = db, db["ids"]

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
        counter = self.ids.find_one_and_update({"_id": "club"}, {"$inc": {"next": 1}}, upsert=True,
                                               return_document=ReturnDocument.AFTER)
        row = {"id": counter["next"], **fields}
        self.db[f"club_{kind}"].insert_one(dict(row))
        return row

    def take_seat(self, game_id, seat, player):
        # two people may click the same seat at once: only the first still finds it empty
        free = {"id": game_id, f"seats.{seat}": None, "seats": {"$ne": player}}
        return self.db["club_games"].update_one(free, {"$set": {f"seats.{seat}": player}}).modified_count == 1

    def leave_seat(self, game_id, seat, player):
        self.db["club_games"].update_one({"id": game_id, f"seats.{seat}": player},
                                         {"$set": {f"seats.{seat}": None}})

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
        self.db["club_games"].update_many({"seats": old}, {"$set": {"seats.$": new}})  # $: the seat found

    def remove(self, player):
        for game in self.db["club_games"].find({"host": player}):
            self.delete_game(game["id"], player)
        self.db["club_people"].delete_many({"player": player})
        self.db["club_messages"].delete_many({"player": player})
        self.db["club_games"].update_many({"seats": player}, {"$set": {"seats.$": None}})


class FileAccounts:
    """The accounts and who is signed in, in data/accounts.json. No two accounts have the same email or
    the same player."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "accounts.json"

    def read(self):
        if not self.path.exists():
            return {"accounts": [], "sessions": []}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for row in data["accounts"] + data["sessions"]:
            for key in {"wrong_at", "until"} & row.keys():
                row[key] = datetime.datetime.fromisoformat(row[key])
        return data

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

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
        """False if the new player already has another account."""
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
        """The account, and it is signed out everywhere."""
        self.end_sessions(email)
        data = self.read()
        data["accounts"] = [a for a in data["accounts"] if a["email"] != email]
        self.write(data)


class MongoAccounts:
    """The same in the collections accounts and sessions. The unique indexes are what refuses a second
    account with the same email or player, even when two people sign up at once."""

    def __init__(self, db):
        self.accounts, self.sessions = db["accounts"], db["sessions"]

    def prepare(self):
        self.accounts.create_index("email", unique=True)
        self.accounts.create_index("player", unique=True)
        self.sessions.create_index("token", unique=True)
        self.sessions.create_index("until", expireAfterSeconds=0)  # MongoDB deletes the old ones itself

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


@cache  # the indexes are asked for once per program
def mongo_accounts():
    accounts = MongoAccounts(database())
    accounts.prepare()
    return accounts


class FileFriends:
    """Who is a friend of whom, the links to invite people and when each player was last here, in
    data/friends.json."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "friends.json"

    def read(self):
        if not self.path.exists():
            return {"friends": [], "links": [], "seen": {}}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for link in data["links"]:
            link["until"] = datetime.datetime.fromisoformat(link["until"])
        data["seen"] = {p: datetime.datetime.fromisoformat(at) for p, at in data["seen"].items()}
        return data

    def write(self, data):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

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
        """The player signed out: they are not online any more."""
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
        """The code of a link of the player that still works after this time, or None."""
        links = [link for link in self.read()["links"] if link["player"] == player and link["until"] > after]
        return links[-1]["code"] if links else None

    def rename(self, old, new):
        """The friends and the links of the player `old` are now of `new`."""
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
    """The same in the collections club_friends, club_links and club_seen."""

    def __init__(self, db):
        self.pairs, self.links, self.last = db["club_friends"], db["club_links"], db["club_seen"]

    def prepare(self):
        self.links.create_index("code", unique=True)
        self.links.create_index("until", expireAfterSeconds=0)  # MongoDB deletes the old ones itself

    def friends(self, player):
        found = {friend for pair in self.pairs.find({"players": player}) for friend in pair["players"]}
        return sorted(found - {player})

    def add(self, player, friend):
        # two clicks at once could add the pair twice: friends() counts it once, and delete() takes them all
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


@cache  # the indexes are asked for once per program
def mongo_friends():
    friends = MongoFriends(database())
    friends.prepare()
    return friends


class FileFeedback:
    """What people report about the site, in data/feedback.json."""

    def __init__(self, path=None):
        self.path = path or config.DATA_DIR / "feedback.json"

    def all(self):
        """The oldest first."""
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def add(self, report):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(self.all() + [report], indent=2), encoding="utf-8")


class MongoFeedback:
    """The same in the feedback collection."""

    def __init__(self, db):
        self.feedback = db["feedback"]

    def all(self):
        return list(self.feedback.find({}, {"_id": 0}).sort("at"))

    def add(self, report):
        self.feedback.insert_one(dict(report))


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


def make_store():
    return MongoGoals(database()) if config.MONGODB_URI else FileGoals()
