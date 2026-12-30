"""
Loads the games data. No other module reads it.

If config.MONGODB_URI is set, the data comes from MongoDB, with one collection per table.
If not, it comes from the Excel file in config.GAMES_FILE, with one sheet per table. That
file is not in Git. There are four raw tables:

jogos       one row per game: date, club, court, minutes, rallies, shots, and the score in sets
            (resultado, e.g. 6-4 3-6 7-5, team 1 first; sets_1, sets_2)
jogadores   one row per player in a game: side, distance, speed, share of time per zone
rallies     one row per rally: duration, number of shots, the team that won the point
            (equipa_ganha: 1 = player1 and player2, 2 = player3 and player4)
pancadas    one row per shot: who hit it, type, zone, ball speed, winner, error, and if the
            opponents hit the next shot from the back (adversario_atras, empty if there is no next
            shot or we don't know its zone)

Rallies and shots have almost a million rows together, which is too much to load in the app.
MongoDB does the counting instead, and save_totals() saves the results in two collections that
the app reads. If they don't exist yet, MongoDB counts everything again, which takes a few seconds.
These are the two totals:

pontos             one row per game and team: the points it won
pancadas_por_tipo  one row per game, player and shot type: shots, errors, winners, and the
                   sum and count of the ball speeds that were measured. respostas counts the next
                   shots of the opponents, and respostas_atras the ones hit from the back

If rallies or pancadas change, save the totals again with:  uv run python -m padelbuddy.data save

The agent only gets jogos, jogadores and these totals. The pages that draw the shots on the court
use positions() and game_positions(), which load the shots of one player or one match.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from threading import Lock

import pandas as pd

from padelbuddy import config, store

RAW_TABLES = ["jogos", "jogadores", "rallies", "pancadas"]
TABLES = ["jogos", "jogadores", "pontos", "pancadas_por_tipo"]
# The columns that positions() and game_positions() read for each shot.
# rally and ordem give the order of the shots.
POSITION = ["relatorio", "jogador", "pancada", "zona", "x", "y", "winner", "erro", "rally", "ordem"]

# The pipelines that count the two totals in MongoDB, with one $group stage each. FLAT takes the fields
# out of _id and puts them next to the counts, so the result looks like the tables above.
FLAT = [{"$replaceWith": {"$mergeObjects": ["$_id", "$$ROOT"]}}, {"$unset": "_id"}]
POINTS = [{"$group": {"_id": {"relatorio": "$relatorio", "equipa_ganha": "$equipa_ganha"},
                      "pontos": {"$sum": 1}}}, *FLAT]
SHOTS = [{"$group": {"_id": {"relatorio": "$relatorio", "jogador": "$jogador", "pancada": "$pancada"},
                     "pancadas": {"$sum": 1},
                     "erros": {"$sum": {"$cond": ["$erro", 1, 0]}},
                     "winners": {"$sum": {"$cond": ["$winner", 1, 0]}},
                     # A third of the shots have no ball speed (empty or NaN), so we only use the others.
                     "velocidade_total": {"$sum": {"$cond": [{"$gt": ["$velocidade_bola_kmh", 0]},
                                                             "$velocidade_bola_kmh", 0]}},
                     "com_velocidade": {"$sum": {"$cond": [{"$gt": ["$velocidade_bola_kmh", 0]}, 1, 0]}},
                     "respostas": {"$sum": {"$cond": [{"$in": ["$adversario_atras", [True, False]]}, 1, 0]}},
                     "respostas_atras": {"$sum": {"$cond": ["$adversario_atras", 1, 0]}}}},
         *FLAT]
TOTALS = {"pontos": ("rallies", POINTS), "pancadas_por_tipo": ("pancadas", SHOTS)}


def save_totals():
    """Counts the rallies and the shots and saves the totals in two collections. $out only replaces the
    old collection when the new one is ready, so the site can stay open while this runs."""
    db = store.database()
    for name, (collection, pipeline) in TOTALS.items():
        db[collection].aggregate([*pipeline, {"$out": name}])


def from_mongodb():
    db = store.database()

    def rows(name):
        found = list(db[name].find({}, {"_id": 0}))
        if not found and name in TOTALS:  # not saved yet, so count them now
            collection, pipeline = TOTALS[name]
            found = list(db[collection].aggregate(pipeline))
        return pd.DataFrame(found)

    # We read the four tables at the same time, because most of the time is spent waiting for the database.
    with ThreadPoolExecutor() as pool:
        return dict(zip(TABLES, pool.map(rows, TABLES), strict=True))


@cache  # reading the file is slow, so we only do it once
def read_file(path):
    if not path.exists():
        raise FileNotFoundError(f"No data at {path}. Set MONGODB_URI in .env: the games are in the database.")
    return pd.read_excel(path, sheet_name=RAW_TABLES)


def from_file():
    raw = read_file(config.GAMES_FILE)
    pontos = raw["rallies"].groupby(["relatorio", "equipa_ganha"]).size().rename("pontos").reset_index()
    shots = raw["pancadas"].groupby(["relatorio", "jogador", "pancada"]).agg(
        pancadas=("erro", "size"), erros=("erro", "sum"), winners=("winner", "sum"),
        velocidade_total=("velocidade_bola_kmh", "sum"), com_velocidade=("velocidade_bola_kmh", "count"),
        respostas=("adversario_atras", "count"), respostas_atras=("adversario_atras", "sum"),
    ).reset_index()
    return {"jogos": raw["jogos"], "jogadores": raw["jogadores"],
            "pontos": pontos, "pancadas_por_tipo": shots}


@cache  # only read once per run
def load():
    """Returns all the tables in a dict, name -> DataFrame."""
    return from_mongodb() if config.MONGODB_URI else from_file()


reading = Lock()  # if two pages open at the same time, the second one waits and the data is only read once


def table(name):
    """Returns one table by its name. If the name is wrong, the error lists the allowed ones."""
    if name not in TABLES:
        raise ValueError(f"Unknown table {name!r}. Allowed: {', '.join(TABLES)}.")
    with reading:
        return load()[name]


def shots_where(column, value):
    """Returns the shots that have this value in this column, one row per shot.
    x is the distance in metres to the middle of the court (negative on the left), y is the distance
    in metres to the net, and zona is the zone of the court."""
    if config.MONGODB_URI:
        columns = {"_id": 0, **dict.fromkeys(POSITION, 1)}
        shots = store.database()["pancadas"].find({column: value}, columns)
        return pd.DataFrame(list(shots), columns=POSITION)
    shots = read_file(config.GAMES_FILE)["pancadas"]
    return shots.loc[shots[column] == value].reindex(columns=POSITION)


@cache  # only read once per player
def positions(player):
    """Returns all the shots of one player."""
    return shots_where("jogador", player)


@cache  # only read once per match
def game_positions(game):
    """Returns all the shots of one match."""
    return shots_where("relatorio", game)


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.data
    if sys.argv[1:] == ["save"]:
        save_totals()
    for name, frame in load().items():
        print(f"{name}: {len(frame)} rows, columns: {', '.join(frame.columns)}")
