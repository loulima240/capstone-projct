"""
The coach's tools: what the model may call, and the only place they run.

Same shape as the Week 5 tools.py:

- each tool has an argument model, whose JSON Schema is what the model reads,
  and a function that receives a validated instance of it and returns a dict;
- run_tool() is the only place a tool runs. An unknown name, invalid arguments
  or an exception come back as a result the agent can act on, never as a crash;
- a tool that destroys data asks the user first, in code.

The games are read through data.py and never changed. The training goals are the
app's own records, in data/goals.json, until a database replaces the file.
"""
import datetime
import json

from pydantic import BaseModel, Field, ValidationError

from padelbuddy import config, data

GOALS = config.DATA_DIR / "goals.json"

TEAM = {"player1": 1, "player2": 1, "player3": 2, "player4": 2}  # the seat in a game -> its team


# ---------------------------------------------------------------- arguments

class NoArguments(BaseModel):
    pass


class PlayerShots(BaseModel):
    player: str = Field(description="The player's code, such as P07, as returned by list_players")
    since: datetime.date | None = Field(default=None, description="Only games on or after this day")
    until: datetime.date | None = Field(default=None, description="Only games on or before this day")


class PlayerMovement(BaseModel):
    player: str = Field(description="The player's code, such as P07, as returned by list_players")


class PlayerPartners(BaseModel):
    player: str = Field(description="The player's code, such as P07, as returned by list_players")


class PairResults(BaseModel):
    player_a: str = Field(description="One player's code, such as P07")
    player_b: str = Field(description="The partner's code, such as P12")


class AddGoal(BaseModel):
    player: str = Field(description="The player's code, such as P07")
    goal: str = Field(description="What to practise, in one short sentence")


class ListGoals(BaseModel):
    player: str | None = Field(default=None, description="Only this player's goals; leave out for all")


class DeleteGoal(BaseModel):
    id: int = Field(description="The id of the goal, as returned by list_goals")


# ---------------------------------------------------------------- data

def games_with_dates():
    """Every player in every game, with the game's date and the player's team."""
    seats = data.table("jogadores")[["relatorio", "lugar", "jogador", "lado"]]
    seats = seats.merge(data.table("jogos")[["relatorio", "data"]], on="relatorio")
    return seats.assign(equipa=seats["lugar"].map(TEAM))


def points_per_game():
    """For each game: the points each team won, and the team that won the game (most points)."""
    points = data.table("rallies").groupby(["relatorio", "equipa_ganha"]).size().unstack(fill_value=0)
    points = points.rename(columns={1: "pontos_1", 2: "pontos_2"})
    points["vencedor"] = (points["pontos_2"] > points["pontos_1"]).map({False: 1, True: 2})
    return points


def games_with_results():
    """games_with_dates(), with the share of points and whether the player's team won each game."""
    games = games_with_dates().join(points_per_game(), on="relatorio")
    games["won_points_pct"] = games.apply(
        lambda row: row[f"pontos_{row['equipa']}"] / (row["pontos_1"] + row["pontos_2"]) * 100, axis=1)
    games["won_game"] = games["vencedor"] == games["equipa"]
    return games


def summary(rows):
    """Games, games won and average share of points won, over some rows of games_with_results()."""
    return {"games": len(rows), "won_games": int(rows["won_game"].sum()),
            "won_points_pct": round(rows["won_points_pct"].mean(), 1) if len(rows) else None}


def unknown_player(player):
    """An error result if the code is not a player, else None."""
    if player not in set(data.table("jogadores")["jogador"]):
        return {"error": f"There is no player {player}. Nothing was read. "
                         "Call list_players to see the player codes."}
    return None


def read_goals():
    """The whole file: the goals, and the id the next one will get."""
    if not GOALS.exists():
        return {"next_id": 1, "goals": []}
    try:
        return json.loads(GOALS.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{GOALS.name} is not valid JSON ({error}). Fix it, or delete it "
                         "to start again with no goals.") from None


def write_goals(goals):
    GOALS.parent.mkdir(exist_ok=True)
    GOALS.write_text(json.dumps(goals, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- tools

def list_players(args):
    seats = data.table("jogadores")
    players = seats.groupby("jogador").agg(side=("lado", "first"), games=("relatorio", "nunique"))
    return {"players": players.reset_index().rename(columns={"jogador": "player"}).to_dict("records")}


def player_shots(args):
    if error := unknown_player(args.player):
        return error
    games = games_with_dates()
    games = games[games["jogador"] == args.player]
    if args.since:
        games = games[games["data"].dt.date >= args.since]
    if args.until:
        games = games[games["data"].dt.date <= args.until]
    shots = data.table("pancadas")
    everyone = shots.groupby("pancada")[["erro", "winner"]].mean() * 100
    mine = shots[(shots["jogador"] == args.player) & shots["relatorio"].isin(games["relatorio"])]
    if mine.empty:
        return {"games": 0, "shots": [], "note": "No shots by this player in these dates."}
    table = mine.groupby("pancada").agg(
        shots=("erro", "size"), errors=("erro", "sum"), winners=("winner", "sum"),
        avg_ball_speed_kmh=("velocidade_bola_kmh", "mean"))
    table["error_pct"] = table["errors"] / table["shots"] * 100
    table["winner_pct"] = table["winners"] / table["shots"] * 100
    table["all_players_error_pct"] = everyone["erro"]
    table["all_players_winner_pct"] = everyone["winner"]
    table = table.round(1).sort_values("shots", ascending=False).reset_index()
    return {"games": len(games), "first_game": games["data"].min().date(),
            "last_game": games["data"].max().date(),
            "shots": table.rename(columns={"pancada": "shot_type"}).to_dict("records")}


def player_movement(args):
    if error := unknown_player(args.player):
        return error
    seats = data.table("jogadores")
    mine = seats[seats["jogador"] == args.player]
    return {
        "games": len(mine),
        "metres_per_minute_of_rally": round((mine["distancia"] / mine["min_rally"]).mean(), 1),
        "avg_speed": round(mine["velocidade_media"].mean(), 2),
        "max_speed": round(mine["velocidade_max"].max(), 2),
        "time_share_pct": {zone: round(mine[zone].mean() * 100, 1) for zone in ["net", "transition", "back"]},
        "all_players_time_share_pct": {zone: round(seats[zone].mean() * 100, 1)
                                       for zone in ["net", "transition", "back"]},
    }


def player_partners(args):
    if error := unknown_player(args.player):
        return error
    games = games_with_results()
    mine = games[games["jogador"] == args.player]
    # The partner is the other player of the same team in the same game.
    partners = mine[["relatorio", "equipa"]].merge(games, on=["relatorio", "equipa"])
    partners = partners[partners["jogador"] != args.player]
    rows = [{"partner": partner, **summary(rows)} for partner, rows in partners.groupby("jogador")]
    rows.sort(key=lambda row: (-row["games"], -row["won_points_pct"]))
    return {"games": len(mine), "overall": summary(mine), "partners": rows}


def pair_results(args):
    for player in (args.player_a, args.player_b):
        if error := unknown_player(player):
            return error
    games = games_with_results()
    a = games[games["jogador"] == args.player_a]
    b = games[games["jogador"] == args.player_b]
    together = a.merge(b[["relatorio", "equipa"]], on=["relatorio", "equipa"])
    return {
        "together": summary(together),
        f"{args.player_a}_with_other_partners": summary(a[~a["relatorio"].isin(together["relatorio"])]),
        f"{args.player_b}_with_other_partners": summary(b[~b["relatorio"].isin(together["relatorio"])]),
    }


def add_goal(args):
    if error := unknown_player(args.player):
        return error
    goals = read_goals()
    # Ids are never reused, so a repeated delete cannot reach a newer goal.
    row = {"id": goals["next_id"], "player": args.player, "goal": args.goal,
           "date": str(datetime.date.today())}
    write_goals({"next_id": row["id"] + 1, "goals": goals["goals"] + [row]})
    return {"saved": row}


def list_goals(args):
    rows = [g for g in read_goals()["goals"] if args.player is None or g["player"] == args.player]
    return {"goals": rows}


def delete_goal(args, confirm):
    goals = read_goals()
    row = next((g for g in goals["goals"] if g["id"] == args.id), None)
    if row is None:
        return {"error": f"No goal has id {args.id}. Nothing was deleted. "
                         "Call list_goals to find the right id."}
    # The user decides, in code: nothing the model writes can skip this check.
    if not confirm(f"Delete goal {row['id']} of {row['player']}: {row['goal']}?"):
        return {"deleted": False, "reason": "The user declined. Nothing was deleted. "
                                            "Do not ask again unless the user asks you to."}
    write_goals({**goals, "goals": [g for g in goals["goals"] if g["id"] != args.id]})
    return {"deleted": row}


# name: (argument model, function, description). The declarations are built from it.
TOOLS = {
    "list_players": (NoArguments, list_players,
                     "List every player's code, playing side and number of games recorded."),
    "player_shots": (PlayerShots, player_shots,
                     "One player's shots by type: count, errors, winners, ball speed, and the error and "
                     "winner rates of all players for comparison. Optionally only between two dates."),
    "player_movement": (PlayerMovement, player_movement,
                        "One player's movement: metres per minute of rally, speed, and share of time "
                        "at the net, in transition and at the back, with the average of all players."),
    "player_partners": (PlayerPartners, player_partners,
                        "Every partner one player has had on the same team: games together, games won "
                        "and share of points won, most games first, and the player's overall record. "
                        "Use it to find who a player plays best with."),
    "pair_results": (PairResults, pair_results,
                     "Games and points two players won together on the same team, and what each won "
                     "with other partners."),
    "add_goal": (AddGoal, add_goal, "Save one training goal for a player."),
    "list_goals": (ListGoals, list_goals, "List the saved training goals with their ids."),
    "delete_goal": (DeleteGoal, delete_goal, "Delete one saved training goal, by its id. Cannot be undone."),
}

# Tools that destroy what the user already has. They receive confirm() and must
# get a yes before acting.
ASK_FIRST = {"delete_goal"}

DECLARATIONS = [
    {"type": "function", "name": name, "description": description, "parameters": model.model_json_schema()}
    for name, (model, _, description) in TOOLS.items()
]


def run_tool(name, arguments, confirm):
    """Run one call the model asked for. Every failure comes back as a result; nothing raises."""
    if name not in TOOLS:
        return {"error": f"There is no tool called {name}. The tools are: {', '.join(TOOLS)}."}
    model, function, _ = TOOLS[name]
    try:
        args = model.model_validate(arguments)
    except ValidationError as error:
        problem = error.errors()[0]
        field = ".".join(str(part) for part in problem["loc"]) or "arguments"
        return {"error": f"Invalid {field}: {problem['msg']}. Fix it and call again."}
    try:
        result = function(args, confirm) if name in ASK_FIRST else function(args)
    except Exception as error:
        # A write that failed half-way may or may not have changed the data. Say
        # so, or the agent will repeat it blindly and write it twice.
        return {"error": f"{name} failed: {str(error).rstrip('.')}. If it writes, it may or may not "
                         "have changed the data: read the data again before repeating it."}
    # The API takes a dict of JSON values: wrap anything else, and turn dates into text.
    if not isinstance(result, dict):
        result = {"result": result}
    return json.loads(json.dumps(result, default=str))


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.tools
    def ask(question):
        return input(f"{question} [y/N] ").strip().lower() == "y"

    print(run_tool("list_players", {}, ask)["players"][:3])
    print(run_tool("player_shots", {"player": "P01"}, ask)["shots"][:2])
    print(run_tool("player_movement", {"player": "P01"}, ask))
    print(run_tool("player_partners", {"player": "P01"}, ask)["partners"][:3])
    print(run_tool("pair_results", {"player_a": "P01", "player_b": "P02"}, ask))
    print(run_tool("player_shots", {"player": "P99"}, ask))
