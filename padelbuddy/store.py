"""
Where the records live: the only module that knows.

Week 10: one MongoDB client per program, the four operations a tool needs behind one
module, ids from a counter so they are never reused, and a file store beside the
database store, chosen by whether MONGODB_URI is set, so the tests and a teammate
without an account still run offline.
"""
import json
from functools import cache

from pymongo import MongoClient, ReturnDocument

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

    def messages(self, count):
        """The last ones, oldest first."""
        return self.read()["messages"][-count:]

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

    def messages(self, count):
        return list(self.db["club_messages"].find({}, {"_id": 0}).sort("id", -1).limit(count))[::-1]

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


def make_club():
    return MongoClub(database()) if config.MONGODB_URI else FileClub()


def make_results():
    return MongoResults(database()) if config.MONGODB_URI else FileResults()


def make_store():
    return MongoGoals(database()) if config.MONGODB_URI else FileGoals()
