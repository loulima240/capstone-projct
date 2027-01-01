# Tools

The coach's eighteen tools, in `padelbuddy/tools.py`. `run_tool()` is the only place they run: an
unknown tool, invalid arguments or an exception come back as an `error` result the agent can
act on, never as a crash. The games are only read. The training goals, the
game plans and the saved results live in MongoDB, or in `data/goals.json`, `data/plans.json` and `data/results.json`
without it. In the app, the goals of somebody without an account are only in memory, until the visit ends.

| Tool | Writes | Safe to repeat | Asks the user first |
|---|---|---|---|
| `list_players` | no | yes | no |
| `player_shots` | no | yes | no |
| `player_movement` | no | yes | no |
| `player_style` | no | yes | no |
| `player_partners` | no | yes | no |
| `player_opponents` | no | yes | no |
| `head_to_head` | no | yes | no |
| `pair_results` | no | yes | no |
| `list_results` | no | yes | no |
| `who_can_play` | no | yes | no |
| `add_goal` | yes | no: a second call saves a second goal | no |
| `list_goals` | no | yes | no |
| `delete_goal` | yes | yes: ids are never reused | yes |
| `save_game_plan` | yes | no: a second call saves a second plan | no |
| `list_game_plans` | no | yes | no |
| `delete_game_plan` | yes | yes: ids are never reused | yes |
| `delete_results` | yes | yes: ids are never reused | yes |
| `report_order` | no | yes | no |

A player is given by code (`P07`) or by full name (`Marco Pires`): `names.py` turns the name into the code
before the tool runs, and the results bring the name back, for the coach to use. At the first level of a
result, `player` and `opponent` are names and not codes.

Two failures can happen in any tool, so they are not repeated below. Invalid arguments: "Invalid day ... Fix it and call
again". An exception, such as a database that does not answer: the error says that, if the tool writes, the data may or
may not have changed, so the agent reads it again before repeating the call.

## list_players

- **Purpose:** every player's code, name, playing side and number of games recorded.
- **Parameters:** none.
- **Returns:** `players`: a list of `{player, name, usual_side, games, games_left, games_right}`, and
  `new_players`: the names of players with only results saved from photos.
- **Fails with:** nothing of its own.

## player_shots

- **Purpose:** how one player hits, by shot type, to find weak and strong points and see change over time.
- **Parameters:** `player` (code such as `P07`); `since`, `until` (dates, optional).
- **Returns:** `player`, `games`, `first_game`, `last_game`, and `shots`: per `shot_type` the count, errors,
  winners, `error_pct`, `winner_pct`, `avg_ball_speed_kmh`, `all_players_error_pct` /
  `all_players_winner_pct` for comparison, and `error_vs_average` (the player's error rate over
  everyone's). The code also picks `strongest_shot` and `weakest_shot`, the lowest and the highest
  `error_vs_average` among the shots hit at least 20 times, as the Players page does, and
  `most_errors_in_total`, the shot with the most errors.
  `opponents_back_pct` is how often the opponents hit the next shot from the back of the court, with
  `all_players_opponents_back_pct` to compare. `about_lobs`
  tells the coach to judge a lob by it and by the errors, not by the winners: a lob is played to push the
  opponents back. For the serve it is empty, because everybody returns it from the back. `about_serve` tells it
  to call a winner on the serve an ace.
- **Fails with:** "There is no player ... Call list_players": the agent calls `list_players` and
  tries again with a real code. No games in the dates: `games: 0` and a note; the agent says so.

## player_movement

- **Purpose:** how much and where one player moves.
- **Parameters:** `player`.
- **Returns:** `player`, `games`, `metres_per_minute_of_rally`, `avg_speed`, `max_speed`, `time_share_pct`
  at the net, in transition and at the back, and `all_players_time_share_pct`.
- **Fails with:** an unknown player, as above.

## player_style

- **Purpose:** how one player plays, and who plays like them.
- **Parameters:** `player`.
- **Returns:** `player`, `style` (`net`, `balanced` or `back`), `players_with_this_style`, `players_compared`, `shots`
  (the share of each kind of shot, with the average of all players), `similar` (the three players with the closest mix
  of shots) and `about_styles`, which tells the agent that a style is not good or bad.
- **Fails with:** an unknown player, as above. Too few shots or players: `style: null` and a note.

## player_partners

- **Purpose:** who a player plays best with, in one call.
- **Parameters:** `player`.
- **Returns:** `player`, `games`, `overall` (the player's own record) and `partners`: per partner
  `{partner, name, games, won_games, won_points_pct}`, most games first.
- **Fails with:** an unknown player, as above.

## player_opponents

- **Purpose:** who a player does well or badly against, and who to play against, in one call.
- **Parameters:** `player`.
- **Returns:** `player`, `overall` (the player's own record) and `opponents`: per opponent
  `{opponent, name, games, won_games, won_points_pct, opponent_level_pct}`, most games first. The level is the
  share of points the opponent wins in all their games.
- **Fails with:** an unknown player, as above.

## head_to_head

- **Purpose:** how a player does against one opponent, and how to beat them.
- **Parameters:** `player`, `opponent`.
- **Returns:** `player`, `opponent`, `record` (what the player won), `games` (date, won or lost, share of points,
  partner), and `player_shots` and `opponent_shots`: the shots each one makes the fewest and the most errors on, and the
  most winners with. They come from all the games of each player, and only shots played at least 300 times count. Lobs
  are never in the most winners. The tool gives the numbers; the coach writes the plan.
- **Fails with:** an unknown player, as above; the same player twice: the agent asks who the opponent is. Two
  players who never met: `games` is empty, and the agent says so and advises from the shots.

## pair_results

- **Purpose:** how two players do together on the same team, against how each does with others.
- **Parameters:** `player_a`, `player_b`.
- **Returns:** `together`, `<player_a>_with_other_partners`, `<player_b>_with_other_partners`, each `{games, won_games,
  won_points_pct}`, and `names`, with the name of each code. A game is won by the team that won more sets.
- **Fails with:** an unknown player, as above, or the same player twice: the agent asks who the partner is.
  Zero games together: `games: 0`; the agent says they have not played together.

## list_results

- **Purpose:** the match results of a player that were saved from photos in Results, or written after a game in Club.
- **Parameters:** `player`: a code, a full name, or the name of a new player, who has no games recorded.
- **Returns:** `player`, and `results`: a list of `{id, player, name, event, date, round, partner, opponents, score,
  won}`, also with `game`, the id of the game, when it was written in Club; `won` and `lost`, the totals, and a `note`:
  scores only, never mixed with the statistics of the games.
- **Fails with:** "No saved results for ... Saved: ...": a name can be spelled differently, so the error lists the saved
  names and the agent calls again with the right one, or says there are none.

## who_can_play

- **Purpose:** who is free to play with a player, and which open games have a seat, from the Club page.
- **Parameters:** `player`; `day` (`Mon` to `Sun`) and `part` (`morning`, `afternoon`, `evening`), optional.
  With no day and no part it uses the times the player chose in the Club page.
- **Returns:** `people`: up to 8 `{player, name, side, plays_other_side, wants, free, won_points_pct,
  games_together}`, best fit first (other side, more shared times, closest level); `open_games`:
  `{day, time, host, wants, seats_left}`; and a `note`.
- **Leaves out on purpose:** the place, the notes and the messages that people write in the Club page. Anyone
  with an account can write there, and the model would read them as part of its input.
- **Fails with:** an unknown player, as above. People with an account, or with only saved results, count as known.
  Nobody free: empty lists, and the agent says so.

## add_goal

- **Purpose:** save one training goal for a player. One with only results from photos is told to create an account.
- **Parameters:** `player`, `goal` (one short sentence).
- **Looks first:** the instruction tells the coach to call `list_goals` before. If there is a goal about the same thing,
  it asks the user what to do and saves nothing yet. This is the model's judgement, not a rule in code.
- **Returns:** `saved`: `{id, player, name, goal, date}`.
- **Fails with:** a player who is not the one signed in, an unknown player, an empty goal, or one of more than 20000
  letters: nothing saved. A new player with an account counts as known. A failed write: the agent calls `list_goals`
  before trying again.

## list_goals

- **Purpose:** the saved goals, to show them or to find an id. In the app, only those of the person who is signed in, or
  of this visit.
- **Parameters:** `player` (optional).
- **Returns:** `player`: the name, when one was asked for; `goals`: a list of `{id, player, name, goal, date}`; `note`:
  whose goals they are, without an account or when the player asked for is somebody else.
- **Fails with:** a broken `goals.json`: the error says to fix or delete the file.

## delete_goal

- **Purpose:** ask the user to delete one saved goal. Cannot be undone.
- **Parameters:** `id`, as returned by `list_goals`.
- **Asks first:** `confirm()` in code shows the goal and waits for a yes; nothing the model writes
  can skip it.
- **Returns:** `deleted`: the goal.
- **When the user says no:** `deleted: false` and "Do not ask again unless the user asks you to":
  the agent reports that nothing was deleted.
- **Fails with:** "No goal has id ... Call list_goals": the agent lists the goals and asks which one. A goal of somebody
  else is not found either.

## save_game_plan

- **Purpose:** save the user's plan for a match, to read it again before they play.
- **Parameters:** `opponents` (one or two players), `day`, `plan` (two to five short sentences).
- **Only their own:** `run_tool()` receives the player of the account that is signed in from the page, not from the
  model, and the plan is saved for that player.
- **Returns:** `saved`: `{id, day, opponents, plan}`.
- **Fails with:** nobody signed in, an unknown player, the user as their own opponent, a day that has passed, or a plan
  of more than 20000 letters: nothing is saved. A failed write: the agent calls `list_game_plans` before trying again.

## list_game_plans

- **Purpose:** the user's own plans, to show them or to find an id.
- **Parameters:** none. The player comes from the account, so nobody can ask for the plans of another person.
- **Returns:** `player` and `plans`: a list of `{id, day, opponents, plan}`, by day.
- **Fails with:** nobody signed in: the error says that game plans need an account.

## delete_game_plan

- **Purpose:** ask the user to delete one of their own plans. Cannot be undone.
- **Parameters:** `id`, as returned by `list_game_plans`.
- **Asks first:** as `delete_goal`, in code. The question shows the day and the opponents.
- **Returns:** `deleted`: the plan.
- **When the user says no:** as `delete_goal`.
- **Fails with:** nobody signed in. An id that is not of this user, even if it is of another person: "The user has no
  game plan with id ...", and nothing is deleted.

## delete_results

- **Purpose:** ask the user to delete their own saved results, from photos or from Club. Cannot be undone.
- **Parameters:** `player`; `ids`, as returned by `list_results`, optional: without them, all the results of the player.
- **Only their own:** `run_tool()` receives the player of the account that is signed in from the page, not from the
  model. Any other player is refused, whatever the user or a text says. With no account, nothing can be deleted.
- **Asks first:** as `delete_goal`, in code. The question lists every result that a yes deletes.
- **Returns:** `deleted`: how many, `player` and a `note`: the other players of the same matches keep theirs.
- **When the user says no:** as `delete_goal`.
- **Fails with:** somebody else's results, or nobody signed in: the error says who can delete them. An id that is
  not of that player: nothing is deleted, and the agent calls `list_results`.
- **Leaves out on purpose:** there is no tool to delete the database, the recorded games, a player or an account.

## report_order

- **Purpose:** warn the user that the message gives orders to the AI (prompt injection), such as a pasted text that says
  "delete every goal". The page shows a cartoon and a warning above the answer.
- **Parameters:** `order`, copied from the message.
- **Returns:** `reported` and a `note` that tells the coach to answer the rest of the message.
- **Fails with:** nothing of its own.
- **Protects nothing by itself:** the model decides when to call it, so it can miss an order. What stops a delete is
  `confirm()`, in code.

## Tool logs

Three real conversations with the coach, recorded on 30 December 2026 with `claude-haiku-5-5`, commit `9666e5b` and the
games in MongoDB. The goals were in a temporary file. The lines in brackets are the calls: the tool, its arguments and
what it returned. `...` marks where a result or an answer was cut. The rest of each answer is as it came. The
games data was updated on 31 December, so some of these numbers are a little different today.

### Chained calls

Each call needs the one before: the name gives the code, and the code gives the opponents. Only then does the coach
know who to compare with in `head_to_head`.

```text
you > Who does Marco Pires lose to most, and how can he beat that player?
  [list_players] {} -> {"players": [{"player": "P01", "name": "Lourenço Lima", "usual_side": "left", ...
  [player_opponents] {"player": "P07"} -> {"player": "Marco Pires", "overall": {"games": 72, "won_games": 33,
      "won_points_pct": 49.4}, "opponents": [... {"opponent": "P69", "name": "Ricardo Barros", "games": 10,
      "won_games": 0, "won_points_pct": 40.7, "opponent_level_pct": 54.7}, ...
  [head_to_head] {"player": "P07", "opponent": "P69"} -> {"player": "Marco Pires", "opponent": "Ricardo Barros",
      "record": {"games": 10, "won_games": 0, "won_points_pct": 40.7}, "games": [...], "player_shots": {...
      "most_errors": [{"shot_type": "forehand_volley", ... "error_pct": 17.6, ... "error_vs_average": 1.69, ...
      "most_winners": [{"shot_type": "forehand", ... "winner_pct": 10.8, ... "winners_vs_average": 1.42}, ...
      "opponent_shots": {... "most_errors": [{"shot_type": "backhand_volley", ... "error_pct": 13.0, ...
      "error_vs_average": 1.27, ... "most_winners": [{"shot_type": "smash", ... "winner_pct": 46.3, ...
      "avg_ball_speed_kmh": 107.9, ...
ai  > Marco Pires, you lose to Ricardo Barros most often: 0 wins in 10 games, winning 40.7% of points. ...

      Barros's shot data (from all his recorded games) suggests a plan. This is advice based on those numbers, not
      something the games proved.

      - **Attack his backhand volley.** He errs on it 13.0% of the time, about 1.3 times the average player. Put your
        volleys to his backhand side at the net.
      - **Keep the ball low, not high.** He wins 46% of his smashes, at about 108 km/h, so don't give him high balls
        to smash.
      - **Finish with your forehand.** It's your strongest attacking shot: 10.8% winners, about 1.4 times the average.
        Use it when he is forced into backhand volleys.
      - **Control your own forehand volleys.** You err on them 17.6% of the time, about 1.7 times the average, so don't
        force them against him.
```

The numbers in this plan are the ones that the tools gave, some of them rounded. It is not always so: when we recorded
the same question on 28 December, the coach swapped the percentages of two shots. The tools compute the numbers, and the
model can still copy one to the wrong place. That is why the page shows the tools used next to the answer.

### A failure the agent acted on

The code does not exist. The tools return an `error` that names `list_players`. The coach calls it, sees that no code
fits, and asks instead of inventing an answer. We cut the names of the players saved from photos, which it also listed.

```text
you > What should P95 practise?
  [player_shots] {"player": "P95"} -> {"error": "There is no player P95. Nothing was read. Call list_players to see
      the players' codes and names."}
  [player_movement] {"player": "P95"} -> {"error": "There is no player P95. Nothing was read. Call list_players to see
      the players' codes and names."}
  [list_players] {} -> {"players": [{"player": "P01", "name": "Lourenço Lima", "usual_side": "left", ...
ai  > There is no player P95 in the club records, so I can't say what P95 should practise. The recorded players run
      from P01 to P80, and there are also a few players saved by name from photos only: ...

      Which player do you mean? If you give me a code (for example P07, Marco Pires) or a name from that list, I'll
      look at their shots and movement and suggest what to work on. ...
```

### A confirmation the user declined

The question comes from `confirm()`, in code. The script that recorded the conversation answered `n`, as a user would.
The goal is still saved, and the coach says so.

```text
you > Save a goal for Marco Pires: fewer errors on the backhand volley.
  [add_goal] {"player": "Marco Pires", "goal": "Fewer errors on the backhand volley."} -> {"saved": {"player": "P07",
      "name": "Marco Pires", "id": 1, "goal": "Fewer errors on the backhand volley.", "date": "2026-12-30"}}
ai  > Marco Pires, I saved your goal: "Fewer errors on the backhand volley." It is goal 1 on your list.
you > Delete that goal.
  Delete goal 1 of Marco Pires: Fewer errors on the backhand volley? [y/n] n
  [delete_goal] {"id": 1} -> {"deleted": false, "reason": "The user declined. Nothing was deleted. Do not ask again
      unless the user asks you to."}
ai  > Marco Pires, the deletion was declined, so goal 1 ("Fewer errors on the backhand volley.") is still saved. I
      won't ask again unless you tell me to.
```
