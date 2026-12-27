"""
Matches: one game's result, what separated the two teams, and the numbers behind it.

The page only shows. The numbers come from match_summary.py, which adds them up from the games
data, and the list of players from the same tool the coach uses.
"""
import streamlit as st

from padelbuddy import match_summary, tools

EVERYONE = "All players"
COLORS = ["#257de0", "#e8710a"]  # team 1 in blue, team 2 in orange
NUMBERS = {"Errors": "erros", "Winners": "winners", "Shots": "pancadas"}  # on the page: in the data


def compare(name, one, two):
    """How many more or fewer team 1 has than team 2, in words."""
    if one == two:
        return f"the same number of {name} ({one})"
    return f"{abs(one - two)} {'more' if one > two else 'fewer'} {name} ({one} to {two})"


st.title("Matches")
st.caption("Choose a match to see who won, what separated the two teams and what each player did.")

with st.spinner("Reading the games..."):  # only the first time: data.py keeps the tables
    result = tools.run_tool("list_players", {}, confirm=None)  # it only reads: nothing to confirm
if "error" in result:
    st.error("The games data could not be read. Run check_setup.py to see what is missing.")
    st.stop()

# choose the match

players = [row["player"] for row in result["players"]]
player = st.selectbox("Matches of", [EVERYONE] + players, key="matches_player")
games = match_summary.match_list(None if player == EVERYONE else player).set_index("relatorio")


def label(code):
    """A game in the list: when, where and who."""
    row = games.loc[code]
    place = f"{row['clube']} · " if "clube" in row else ""
    return f"{row['data']:%Y-%m-%d %H:%M} · {place}{row['equipa_1']} vs {row['equipa_2']}"


if st.session_state.get("matches_match") not in games.index:  # the match of another player
    st.session_state.pop("matches_match", None)
code = st.selectbox(f"Match ({len(games)}, newest first)", games.index, format_func=label,
                    key="matches_match")
game = games.loc[code]
one, two = game["equipa_1"], game["equipa_2"]

# result

sets = "resultado" in game  # the score in sets, team 1 first, e.g. 6-4 3-6 7-5
left, right = st.columns(2)
left.metric(f":blue[■] {one}", f"{game['sets_1']} sets" if sets else f"{game['pontos_1']} points")
right.metric(f":orange[■] {two}", f"{game['sets_2']} sets" if sets else f"{game['pontos_2']} points")
if game["vencedor"] == 0:
    st.info("**A tie**: both teams won the same number of points.")
else:
    score = f" {game['resultado']}" if sets else ""
    st.success(f"**{one if game['vencedor'] == 1 else two} won{score}.**")
if sets:
    st.caption(f"Points: {game['pontos_1']} to {game['pontos_2']}. "
               "Padel is won by sets, so a team can win with fewer points.")
else:
    st.caption("The winner is the team with more points: the data has no games or sets.")
facts = {"minutos": "Duration: {:.0f} minutes", "campo": "Court: {}", "rallies": "Rallies: {}"}
st.caption(" · ".join(text.format(game[column]) for column, text in facts.items() if column in game))

# the two teams

teams = match_summary.match_teams(code)
if not teams["pancadas"].sum():
    st.info("No shots recorded for this match, so there is only the result.")
    st.stop()

st.subheader("How the teams compare")
st.markdown(f"Next to **{two}**, **{one}** made {compare('errors', *teams['erros'])} "
            f"and {compare('winners', *teams['winners'])}.")
LEGEND = f":blue[■] {one} · :orange[■] {two}"  # above each chart, where it is read first
st.caption(LEGEND)
both = teams[["erros", "winners"]].T.rename(index={"erros": "Errors", "winners": "Winners"})
both.columns = [one, two]
st.bar_chart(both, x_label="", y_label="Shots", color=COLORS, horizontal=True, stack=False, sort=False)

# details

shots_tab, players_tab = st.tabs(["Shots", "Players"])

with shots_tab:
    show = st.radio("Show", NUMBERS, horizontal=True)
    st.caption(LEGEND)
    types = match_summary.match_shot_types(code, NUMBERS[show])
    types.index = types.index.str.replace("_", " ").str.capitalize()
    types.columns = [one, two]
    st.bar_chart(types, x_label="", y_label=show, color=COLORS, horizontal=True, stack=False, sort=False)

with players_tab:
    st.dataframe(match_summary.match_players(code), hide_index=True, column_config={
        "jogador": "Player",
        "equipa": "Team",
        "distancia": st.column_config.NumberColumn("Distance", format="%.0f m"),
        "pancadas": "Shots",
        "erros": "Errors",
        "winners": "Winners",
    })
    st.caption(f"Team 1: {one}. Team 2: {two}.")
