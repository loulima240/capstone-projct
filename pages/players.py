"""
Players: one player's profile and how it changes over time.

The page only shows: the statistics come from the coach's tools, and player_summary.py chooses the
strongest shots, what to practise and the best partner, and makes the monthly numbers.
"""
import pandas as pd
import streamlit as st

from padelbuddy import player_summary, tools

EVERYONE = "All players"
COLORS = ["#257de0", "#9c9c9c"]  # the player in blue, everyone in grey


def read(name, **arguments):
    """One tool's result. These tools only read, so there is never anything to confirm."""
    result = tools.run_tool(name, arguments, confirm=lambda question: False)
    if "error" in result:
        st.error("The games data could not be read. Run check_setup.py to see what is missing.")
        st.stop()
    return result


def shot_lines(shots):
    """One line per shot: the player's errors next to everyone's."""
    return "\n".join(f"- **{shot_name(s['shot_type'])}**: {s['error_pct']}% errors "
                     f"(all: {s['all_players_error_pct']}%)" for s in shots)


def shot_name(shot_type):
    return shot_type.replace("_", " ").capitalize()


st.title("Players")
st.caption("Choose a player to see what they do well, what to practise and who they win with.")

with st.spinner("Reading the games..."):  # only the first time: data.py keeps the tables
    games = {row["player"]: row["games"] for row in read("list_players")["players"]}

player = st.selectbox("Player", games, format_func=lambda code: f"{code} (games: {games[code]})")

# ---------------------------------------------------------------- summary

partners = read("player_partners", player=player)
overall = partners["overall"]

side, played, won, points = st.columns(4)
side.metric("Usual side", player_summary.usual_side(player).capitalize())
played.metric("Games", overall["games"])
won.metric("Games won", overall["won_games"])
points.metric("Points won", f"{overall['won_points_pct']}%", help="Average of the player's games.")

# ---------------------------------------------------------------- at a glance

shots = read("player_shots", player=player)["shots"]
strong, weak = player_summary.strong_and_weak(shots)
best = player_summary.best_partner(partners["partners"])

good, practise = st.columns(2)
good.success("**Strongest shots**\n\n" + (shot_lines(strong) or "No shot stands out yet."))
intro = ""
if weak and weak[0]["error_vs_average"] <= 1:
    intro = "No shot is worse than average. The first one to look at:\n\n"
practise.warning("**To practise**\n\n" + intro + (shot_lines(weak) or "No shot stands out yet."))
if best:
    st.info(f"**Best partner: {best['partner']}**, {best['won_points_pct']}% of the points won "
            f"in {best['games']} games together.")
st.caption("Compared with the errors of all players, on shots played at least "
           f"{player_summary.MIN_SHOTS} times. "
           f"Partners with at least {player_summary.MIN_GAMES} games together.")

# ---------------------------------------------------------------- details

LEGEND = f":blue[■] {player} · :gray[■] {EVERYONE}"  # above each chart, where it is read first
shots_tab, movement_tab, time_tab, partners_tab = st.tabs(["Shots", "Movement", "Over time", "Partners"])

with shots_tab:
    if not shots:
        st.info("No shots recorded for this player.")
    else:
        st.markdown("**How often does each shot end in an error?** Shorter is better.")
        st.caption(LEGEND)
        shots = pd.DataFrame(shots)
        shots["shot_type"] = shots["shot_type"].map(shot_name)
        recorded = shots["all_players_error_pct"] > 0
        errors = shots[recorded].set_index("shot_type")[["error_pct", "all_players_error_pct"]]
        errors.columns = [player, EVERYONE]
        st.bar_chart(errors, x_label="", y_label="Errors (%)", color=COLORS,
                     horizontal=True, stack=False, sort=False)
        if not recorded.all():
            st.caption("Not in the chart, because the data has no errors by any player: "
                       f"{', '.join(shots[~recorded]['shot_type'])}.")
        with st.expander("All the numbers"):
            st.dataframe(shots, hide_index=True, column_config={
                "shot_type": "Shot",
                "shots": "Shots",
                "errors": None,  # None hides a column: the percentages say it better
                "winners": None,
                "error_pct": st.column_config.NumberColumn("Errors", format="%.1f%%"),
                "winner_pct": st.column_config.NumberColumn("Winners", format="%.1f%%"),
                "avg_ball_speed_kmh": st.column_config.NumberColumn("Ball speed", format="%.0f km/h"),
                "all_players_error_pct": st.column_config.NumberColumn("Errors, all", format="%.1f%%"),
                "all_players_winner_pct": st.column_config.NumberColumn("Winners, all", format="%.1f%%"),
                "error_vs_average": None,
            })

with movement_tab:
    movement = read("player_movement", player=player)
    st.markdown("**Where on the court does the player spend the time?**")
    st.caption(LEGEND)
    zones = pd.DataFrame({player: movement["time_share_pct"],
                          EVERYONE: movement["all_players_time_share_pct"]})
    zones.index = zones.index.str.capitalize()
    st.bar_chart(zones, x_label="", y_label="Time (%)", color=COLORS,
                 horizontal=True, stack=False, sort=False)
    st.caption(f"{player} covers {movement['metres_per_minute_of_rally']} metres per minute of rally.")

with time_tab:
    months = player_summary.by_month(player)
    if len(months) < 2:
        st.info("This player has games in only one month, so there is no change to show yet.")
    else:
        st.markdown("**Points won, month by month.** Higher is better.")
        st.line_chart(months["points_won_pct"], x_label="", y_label="Points won (%)",
                      color=COLORS[0], height=240)
        errors = months["error_pct"].dropna()
        if not errors.empty:
            st.markdown("**Shots that ended in an error, month by month.** Lower is better.")
            st.line_chart(errors, x_label="", y_label="Errors (%)", color=COLORS[0], height=240)

with partners_tab:
    st.markdown("**Who does the player win with?** Most games together first.")
    st.dataframe(pd.DataFrame(partners["partners"]), hide_index=True, column_config={
        "partner": "Partner",
        "games": "Games together",
        "won_games": "Games won",
        "won_points_pct": st.column_config.NumberColumn("Points won", format="%.1f%%"),
    })
