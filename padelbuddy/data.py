"""
The games data: the only module that reads it.

The data is simulated (simulacao.ipynb, in the TiePlayer format) and lives in
config.GAMES_FILE, outside Git. Each sheet of the Excel file is one table:

jogos       one row per game: date, club, court, minutes, rallies, shots
jogadores   one row per player in a game: side, distance, speed, share of time per zone
rallies     one row per rally: duration, number of shots, the team that won the point
            (equipa_ganha: 1 = player1 and player2, 2 = player3 and player4)
pancadas    one row per shot: who hit it, type, zone, ball speed, winner, error

The sheet jogadores_simulados is NOT loaded: it holds the level, weak point and strong
point chosen for each simulated player, the answers the agent must find on its own.
"""
from functools import cache

import pandas as pd

from padelbuddy import config

TABLES = ["jogos", "jogadores", "rallies", "pancadas"]


@cache  # reading the Excel file takes several seconds: read it once per run
def load():
    """Every table, a dict of name -> DataFrame."""
    if not config.GAMES_FILE.exists():
        raise FileNotFoundError(
            f"No data at {config.GAMES_FILE}. Copy dados_simulados.xlsx into the data/ folder."
        )
    return pd.read_excel(config.GAMES_FILE, sheet_name=TABLES)


def table(name):
    """One table by name. An unknown name raises, naming the allowed ones."""
    if name not in TABLES:
        raise ValueError(f"Unknown table {name!r}. Allowed: {', '.join(TABLES)}.")
    return load()[name]


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.data
    for name, frame in load().items():
        print(f"{name}: {len(frame)} rows, columns: {', '.join(frame.columns)}")
