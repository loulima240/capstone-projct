"""
Groups the players by how they play, with the clustering from Machine Learning II. The steps are the ones
of notebooks/playing_styles.ipynb, where we explain each choice.

We use the percentage of each kind of shot, without the serve, because everyone has to serve. Winners and
errors are not used. They say how well someone plays, and a style is not good or bad.
"""
from functools import cache

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from padelbuddy import features

KINDS = {
    "forehand": "groundstrokes", "backhand": "groundstrokes",
    "forehand_volley": "volleys", "backhand_volley": "volleys",
    "forehand_lob": "lobs", "backhand_lob": "lobs",
    "overhead": "overheads", "smash": "smashes",
}
FEATURES = ["volleys", "overheads", "smashes", "lobs", "groundstrokes"]
STYLES = ["back", "balanced", "net"]  # from the group with the fewest volleys to the one with the most
MIN_PLAYERS = 20  # with fewer players, groups would not mean much


def shares():
    """Returns one row per player, with the percentage of each kind of shot."""
    shots = features.table("pancadas_por_tipo")
    shots = shots[shots["pancada"] != "serve"]
    kind = shots["pancada"].map(KINDS).rename("kind")
    totals = shots.groupby(["jogador", kind])["pancadas"].sum().unstack(fill_value=0)
    totals = totals.reindex(columns=FEATURES, fill_value=0)
    return totals.div(totals.sum(axis=1), axis=0) * 100


@cache  # only calculated once per run, because the games don't change while the app runs
def groups():
    """Returns the shares, the same values scaled, and the style of each player. None with too few
    players."""
    players = shares()
    if len(players) < MIN_PLAYERS:
        return None
    scaled = StandardScaler().fit_transform(players)
    labels = KMeans(n_clusters=3, random_state=42, n_init=10).fit_predict(scaled)
    # The number of a cluster has no meaning, so we order them by volleys to give them a name.
    order = players.groupby(labels)["volleys"].mean().sort_values().index
    style = pd.Series(labels, index=players.index).map(dict(zip(order, STYLES, strict=True)))
    return players, pd.DataFrame(scaled, index=players.index), style


def player_style(player, count=3):
    """Returns the player's style, the share of each kind of shot next to the average player, and who plays
    in the most similar way. None if the player has no shots or there are too few players."""
    found = groups()
    if found is None or player not in found[0].index:
        return None
    players, scaled, style = found
    distances = np.sqrt(((scaled - scaled.loc[player]) ** 2).sum(axis=1)).drop(player)
    average = players.mean()
    return {
        "style": style[player],
        "players_with_this_style": int((style == style[player]).sum()),
        "players_compared": len(players),
        "shots": [{"kind": kind, "pct": round(players.loc[player, kind], 1),
                   "all_players_pct": round(average[kind], 1)} for kind in FEATURES],
        "similar": [{"player": other, "style": style[other]} for other in distances.nsmallest(count).index],
    }


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.styles
    print(groups()[2].value_counts())
    print(player_style("P52"))
