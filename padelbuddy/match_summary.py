"""
The numbers of the Matches page. It has the list of games and the totals of one game by team, player
and shot. We calculate them from the tables of features.py, which are never changed.
"""
from padelbuddy import features, names


def match_list(player=None):
    """Returns one row per game, newest first, with the names of both teams. With a player, only their
    games."""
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
    """Returns the shots of one game, with one row per player and shot type and the player's team."""
    seats, shots = features.table("jogadores").dropna(subset="jogador"), features.table("pancadas_por_tipo")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa"]]
    return shots[shots["relatorio"] == game].merge(seats, on="jogador")


def match_players(game):
    """Returns the players of one game in court order, with team, metres covered, shots, errors and
    winners."""
    seats = features.table("jogadores").dropna(subset="jogador").sort_values("lugar")
    seats = seats.loc[seats["relatorio"] == game, ["jogador", "equipa", "distancia"]]
    totals = match_shots(game).groupby("jogador")[["pancadas", "erros", "winners"]].sum()
    return seats.merge(totals, on="jogador", how="left")  # players without shots stay, with no numbers


def match_teams(game):
    """Returns the shots, errors and winners of each team in one game. Rows 1 and 2, with zero if there
    are none."""
    totals = match_shots(game).groupby("equipa")[["pancadas", "erros", "winners"]].sum()
    return totals.reindex([1, 2], fill_value=0).astype(int)


def match_shot_types(game, column):
    """Returns one column (pancadas, erros or winners) per shot type, team 1 next to team 2, most played
    first."""
    shots = match_shots(game)
    order = shots.groupby("pancada")["pancadas"].sum().sort_values(ascending=False).index
    counts = shots.pivot_table(index="pancada", columns="equipa", values=column, aggfunc="sum", fill_value=0)
    return counts.reindex(index=order, columns=[1, 2], fill_value=0).astype(int)
