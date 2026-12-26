"""
Players: one player's profile and how it changes over time.

The numbers come from the same tools the coach uses, so the page and the coach never disagree.
Only the monthly averages are made here, from the tables of features.py.
"""
import pandas as pd
import streamlit as st

from padelbuddy import features, tools

EVERYONE = "All players"
COLORS = ["#257de0", "#9c9c9c"]  # the player in blue, everyone in grey


def read(name, **arguments):
    """One tool's result. These tools only read, so there is never anything to confirm."""
    result = tools.run_tool(name, arguments, confirm=lambda question: False)
    if "error" in result:
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")
        st.stop()
    return result


st.title("Players")

with st.spinner("Reading the games..."):  # only the first time: data.py keeps the tables
    games = {row["player"]: row["games"] for row in read("list_players")["players"]}

player = st.selectbox("Player", games, format_func=lambda code: f"{code} (games: {games[code]})")

# ---------------------------------------------------------------- summary

seats = features.table("jogadores")
mine = seats[seats["jogador"] == player]  # one row per game of this player
partners = read("player_partners", player=player)
overall = partners["overall"]

side, played, won, points = st.columns(4)
side.metric("Usual side", mine["lado"].mode()[0].capitalize())
played.metric("Games", overall["games"])
won.metric("Games won", overall["won_games"])
points.metric("Points won", f"{overall['won_points_pct']}%")

# ---------------------------------------------------------------- shots

st.subheader("Shots")
shots = pd.DataFrame(read("player_shots", player=player)["shots"])
if shots.empty:
    st.info("No shots recorded for this player.")
else:
    shots["shot_type"] = shots["shot_type"].str.replace("_", " ").str.capitalize()
    st.caption("Errors: share of each shot that ended in an error, most played shots first.")
    errors = shots.set_index("shot_type")[["error_pct", "all_players_error_pct"]]
    errors.columns = [player, EVERYONE]
    st.bar_chart(errors, x_label="", y_label="Errors (%)", color=COLORS,
                 horizontal=True, stack=False, sort=False)
    no_errors = shots[shots["all_players_error_pct"] == 0]["shot_type"]
    if not no_errors.empty:  # an empty row in the chart is a 0, not a missing shot
        st.caption(f"No bar: the data has no errors by any player on {', '.join(no_errors)}.")
    st.dataframe(shots, hide_index=True, column_config={
        "shot_type": "Shot",
        "shots": "Shots",
        "errors": None,  # None hides a column: the percentages say it better
        "winners": None,
        "error_pct": st.column_config.NumberColumn("Errors", format="%.1f%%"),
        "winner_pct": st.column_config.NumberColumn("Winners", format="%.1f%%"),
        "avg_ball_speed_kmh": st.column_config.NumberColumn("Ball speed", format="%.0f km/h"),
        "all_players_error_pct": None,
        "all_players_winner_pct": st.column_config.NumberColumn("Winners, all players", format="%.1f%%"),
        "error_vs_average": st.column_config.NumberColumn(
            "Errors vs average", format="%.2f", help="Below 1: fewer errors than the average player."),
    })

# ---------------------------------------------------------------- movement

st.subheader("Movement")
movement = read("player_movement", player=player)
st.caption(f"Share of time in each zone of the court. {player} covers "
           f"{movement['metres_per_minute_of_rally']} metres per minute of rally.")
zones = pd.DataFrame({player: movement["time_share_pct"], EVERYONE: movement["all_players_time_share_pct"]})
zones.index = zones.index.str.capitalize()
st.bar_chart(zones, x_label="", y_label="Time (%)", color=COLORS, horizontal=True, stack=False, sort=False)

# ---------------------------------------------------------------- over time

st.subheader("Over time")
points_by_month = mine.groupby(mine["data"].dt.strftime("%Y-%m"))["pct_pontos"].mean()
if len(points_by_month) < 2:
    st.info("This player has games in only one month, so there is no change to show yet.")
else:
    st.caption("Points won by the player's team, average of each month's games.")
    st.line_chart(points_by_month, x_label="Month", y_label="Points won (%)", color=COLORS[0], height=240)
    if not shots.empty:
        counts = features.table("pancadas_por_tipo")
        counts = counts[counts["jogador"] == player]
        totals = counts.groupby(counts["data"].dt.strftime("%Y-%m"))[["pancadas", "erros"]].sum()
        st.caption("Shots that ended in an error, each month.")
        st.line_chart(totals["erros"] / totals["pancadas"] * 100, x_label="Month", y_label="Errors (%)",
                      color=COLORS[0], height=240)

# ---------------------------------------------------------------- partners

st.subheader("Partners")
st.dataframe(pd.DataFrame(partners["partners"]), hide_index=True, column_config={
    "partner": "Partner",
    "games": "Games together",
    "won_games": "Games won",
    "won_points_pct": st.column_config.NumberColumn("Points won", format="%.1f%%"),
})
