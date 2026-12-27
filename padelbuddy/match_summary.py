"""
The numbers of the Matches page: the list of games, and one game's totals by team, player and shot.

They are added up from the tables of features.py, which are never changed. The page only shows them.
"""
from padelbuddy import features, names


def match_list(player=None):
    """One row per game, newest first, with the names of both teams. With a player: only their games."""
    seats = features.table("jogadores").dropna(subset="jogador").sort_values("lugar")
    games = features.table("jogos").sort_values("data", ascending=False)
    for team in (1, 2):
        pairs = seats[seats["equipa"] == team].groupby("relatorio")["jogador"].agg(
            lambda pair: " & ".join(names.name(player) for player in pair))
        games[f"equipa_{team}"] = games["relatorio"].map(pairs).fillna(f"Team {team}")
    if player:
        games = games[games["relatorio"].isin(seats.loc[seats["jogador"] == player, "relatorio"])]
    return games


def match_shots(game):
    """One game's shots: one row per player and shot type, with the player's team."""
    seats, shots = features.table("jogadores").dropna(subset="jogador"), features.table("pancadas_por_tipo")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa"]]
    return shots[shots["relatorio"] == game].merge(seats, on="jogador")


def match_players(game):
    """One game's players in court order: team, metres covered, shots, errors and winners."""
    seats = features.table("jogadores").dropna(subset="jogador").sort_values("lugar")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa", "distancia"]]
    totals = match_shots(game).groupby("jogador")[["pancadas", "erros", "winners"]].sum()
    return seats.merge(totals, on="jogador", how="left")  # a player without shots stays, with no numbers


def match_teams(game):
    """One game's shots, errors and winners of each team: rows 1 and 2, zero where there are none."""
    totals = match_shots(game).groupby("equipa")[["pancadas", "erros", "winners"]].sum()
    return totals.reindex([1, 2], fill_value=0).astype(int)


def match_shot_types(game, column):
    """One column (pancadas, erros or winners) per shot type, team 1 next to team 2, most played first."""
    shots = match_shots(game)
    order = shots.groupby("pancada")["pancadas"].sum().sort_values(ascending=False).index
    counts = shots.pivot_table(index="pancada", columns="equipa", values=column, aggfunc="sum", fill_value=0)
    return counts.reindex(index=order, columns=[1, 2], fill_value=0).astype(int)
