"""
The games data: the only module that reads it.

The data lives in MongoDB when config.MONGODB_URI is set (one collection per table), and
otherwise in config.GAMES_FILE, outside Git, one sheet per table. Four raw tables:

jogos       one row per game: date, club, court, minutes, rallies, shots, and the score in sets
            (resultado, e.g. 6-4 3-6 7-5, team 1 first; sets_1, sets_2)
jogadores   one row per player in a game: side, distance, speed, share of time per zone
rallies     one row per rally: duration, number of shots, the team that won the point
            (equipa_ganha: 1 = player1 and player2, 2 = player3 and player4)
pancadas    one row per shot: who hit it, type, zone, ball speed, winner, error

Rallies and shots are close to a million rows, too many to bring into the app. So the
database counts them on its side, save_totals() keeps the totals in two collections, and the app reads
those. Without them it asks the database to count again, which takes seconds:

pontos             one row per game and team: the points it won
pancadas_por_tipo  one row per game, player and shot type: shots, errors, winners, and the
                   sum and count of the ball speeds that were measured

If rallies or pancadas change, run save_totals() again:  uv run python -m padelbuddy.data save

Nothing else in the data reaches the agent. The Players page also draws where one player hits the ball:
positions() brings that player's shots only.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from threading import Lock

import pandas as pd

from padelbuddy import config, store

RAW_TABLES = ["jogos", "jogadores", "rallies", "pancadas"]
TABLES = ["jogos", "jogadores", "pontos", "pancadas_por_tipo"]
# What positions() and game_positions() read of each shot. rally and ordem say which one came after which.
POSITION = ["relatorio", "jogador", "pancada", "zona", "x", "y", "winner", "erro", "rally", "ordem"]

# The same two totals, asked of MongoDB: one $group stage each, run on the database's side. FLAT then puts
# what is inside _id next to the counts, as in the tables above.
FLAT = [{"$replaceWith": {"$mergeObjects": ["$_id", "$$ROOT"]}}, {"$unset": "_id"}]
POINTS = [{"$group": {"_id": {"relatorio": "$relatorio", "equipa_ganha": "$equipa_ganha"},
                      "pontos": {"$sum": 1}}}, *FLAT]
SHOTS = [{"$group": {"_id": {"relatorio": "$relatorio", "jogador": "$jogador", "pancada": "$pancada"},
                     "pancadas": {"$sum": 1},
                     "erros": {"$sum": {"$cond": ["$erro", 1, 0]}},
                     "winners": {"$sum": {"$cond": ["$winner", 1, 0]}},
                     # A third of the shots have no ball speed (empty or NaN): sum and count the others.
                     "velocidade_total": {"$sum": {"$cond": [{"$gt": ["$velocidade_bola_kmh", 0]},
                                                             "$velocidade_bola_kmh", 0]}},
                     "com_velocidade": {"$sum": {"$cond": [{"$gt": ["$velocidade_bola_kmh", 0]}, 1, 0]}}}},
         *FLAT]
TOTALS = {"pontos": ("rallies", POINTS), "pancadas_por_tipo": ("pancadas", SHOTS)}


def save_totals():
    """Counts the rallies and the shots and keeps the totals in two collections. Each one replaces the one
    before it only when it is complete ($out), so the site can be open meanwhile."""
    db = store.database()
    for name, (collection, pipeline) in TOTALS.items():
        db[collection].aggregate([*pipeline, {"$out": name}])


def from_mongodb():
    db = store.database()

    def rows(name):
        found = list(db[name].find({}, {"_id": 0}))
        if not found and name in TOTALS:  # not saved yet: count them now
            collection, pipeline = TOTALS[name]
            found = list(db[collection].aggregate(pipeline))
        return pd.DataFrame(found)

    with ThreadPoolExecutor() as pool:  # the four at the same time: most of it is waiting for the database
        return dict(zip(TABLES, pool.map(rows, TABLES), strict=True))


@cache  # reading the file is slow: once per file
def read_file(path):
    if not path.exists():
        raise FileNotFoundError(f"No data at {path}. Set MONGODB_URI in .env to read the games from the database.")
    return pd.read_excel(path, sheet_name=RAW_TABLES)


def from_file():
    raw = read_file(config.GAMES_FILE)
    pontos = raw["rallies"].groupby(["relatorio", "equipa_ganha"]).size().rename("pontos").reset_index()
    shots = raw["pancadas"].groupby(["relatorio", "jogador", "pancada"]).agg(
        pancadas=("erro", "size"), erros=("erro", "sum"), winners=("winner", "sum"),
        velocidade_total=("velocidade_bola_kmh", "sum"), com_velocidade=("velocidade_bola_kmh", "count"),
    ).reset_index()
    return {"jogos": raw["jogos"], "jogadores": raw["jogadores"],
            "pontos": pontos, "pancadas_por_tipo": shots}


@cache  # read once per run
def load():
    """Every table, a dict of name -> DataFrame."""
    return from_mongodb() if config.MONGODB_URI else from_file()


reading = Lock()  # two pages that open at the same time wait for one read, instead of reading twice


def table(name):
    """One table by name. An unknown name raises, naming the allowed ones."""
    if name not in TABLES:
        raise ValueError(f"Unknown table {name!r}. Allowed: {', '.join(TABLES)}.")
    with reading:
        return load()[name]


def shots_where(column, value):
    """One row per shot whose column has this value: who hit it, the type, where, winner or error.
    x: metres from the middle of the court (left is negative); y: metres from the net; zona: the zone."""
    if config.MONGODB_URI:
        columns = {"_id": 0, **dict.fromkeys(POSITION, 1)}
        shots = store.database()["pancadas"].find({column: value}, columns)
        return pd.DataFrame(list(shots), columns=POSITION)
    shots = read_file(config.GAMES_FILE)["pancadas"]
    return shots.loc[shots[column] == value].reindex(columns=POSITION)


@cache  # one read per player and run
def positions(player):
    """Every shot of one player."""
    return shots_where("jogador", player)


@cache  # one read per match and run
def game_positions(game):
    """Every shot of one match."""
    return shots_where("relatorio", game)


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.data
    if sys.argv[1:] == ["save"]:
        save_totals()
    for name, frame in load().items():
        print(f"{name}: {len(frame)} rows, columns: {', '.join(frame.columns)}")
