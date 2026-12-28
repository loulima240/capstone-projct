# Tools

The coach's tools, in `padelbuddy/tools.py`. `run_tool()` is the only place they run: an
unknown tool, invalid arguments or an exception come back as an `error` result the agent can
act on, never as a crash. The games are only read; the training goals live in
`data/goals.json`.

| Tool | Writes | Safe to repeat | Asks the user first |
|---|---|---|---|
| `list_players` | no | yes | no |
| `player_shots` | no | yes | no |
| `player_movement` | no | yes | no |
| `player_partners` | no | yes | no |
| `player_opponents` | no | yes | no |
| `head_to_head` | no | yes | no |
| `pair_results` | no | yes | no |
| `who_can_play` | no | yes | no |
| `add_goal` | yes | no: a second call saves a second goal | no |
| `list_goals` | no | yes | no |
| `delete_goal` | yes | yes: ids are never reused | yes |
| `delete_results` | yes | yes: ids are never reused | yes |

A player is given by code (`P07`) or by full name (`Marco Pires`): `names.py` turns the name into the code
before the tool runs, and the results bring the name back, for the coach to use.

## list_players

- **Purpose:** every player's code, name, playing side and number of games recorded.
- **Parameters:** none.
- **Returns:** `players`: a list of `{player, name, usual_side, games, games_left, games_right}`, and
  `new_players`: the names of players with only results saved from photos.
- **Fails with:** nothing of its own.

## player_shots

- **Purpose:** how one player hits, by shot type, to find weak and strong points and see change over time.
- **Parameters:** `player` (code such as `P07`); `since`, `until` (dates, optional).
- **Returns:** `games`, `first_game`, `last_game`, and `shots`: per `shot_type` the count, errors,
  winners, `error_pct`, `winner_pct`, `avg_ball_speed_kmh`, `all_players_error_pct` /
  `all_players_winner_pct` for comparison, and `error_vs_average` (the player's error rate over
  everyone's). The code also picks `weakest_shot`, the highest `error_vs_average` among the shots hit
  at least 20 times, as the Players page does, and `most_errors_in_total`, the shot with the most errors.
- **Fails with:** "There is no player ... Call list_players": the agent calls `list_players` and
  tries again with a real code. No games in the dates: `games: 0` and a note; the agent says so.

## player_movement

- **Purpose:** how much and where one player moves.
- **Parameters:** `player`.
- **Returns:** `games`, `metres_per_minute_of_rally`, `avg_speed`, `max_speed`, `time_share_pct`
  at the net, in transition and at the back, and `all_players_time_share_pct`.
- **Fails with:** an unknown player, as above.

## player_partners

- **Purpose:** who a player plays best with, in one call.
- **Parameters:** `player`.
- **Returns:** `games`, `overall` (the player's own record) and `partners`: per partner
  `{partner, name, games, won_games, won_points_pct}`, most games first.
- **Fails with:** an unknown player, as above.

## player_opponents

- **Purpose:** who a player does well or badly against, and who to play against, in one call.
- **Parameters:** `player`.
- **Returns:** `overall` (the player's own record) and `opponents`: per opponent
  `{opponent, name, games, won_games, won_points_pct, opponent_level_pct}`, most games first. The level is the
  share of points the opponent wins in all their games.
- **Fails with:** an unknown player, as above.

## head_to_head

- **Purpose:** how a player does against one opponent, and how to beat them.
- **Parameters:** `player`, `opponent`.
- **Returns:** `record` (what the player won), `games` (date, won or lost, share of points, partner), and
  `player_shots` and `opponent_shots`: the shots each one makes the fewest and the most errors on, and the most
  winners with. They come from all the games of each player, and only shots played at least 300 times count.
  The tool gives the numbers; the coach writes the plan.
- **Fails with:** an unknown player, as above; the same player twice: the agent asks who the opponent is. Two
  players who never met: `games` is empty, and the agent says so and advises from the shots.

## pair_results

- **Purpose:** how two players do together on the same team, against how each does with others.
- **Parameters:** `player_a`, `player_b`.
- **Returns:** `together`, `<player_a>_with_other_partners`, `<player_b>_with_other_partners`, each
  `{games, won_games, won_points_pct}`. A game is won by the team that won more sets.
- **Fails with:** an unknown player, as above. Zero games together: `games: 0`; the agent says
  they have not played together.

## who_can_play

- **Purpose:** who is free to play with a player, and which open games have a seat, from the Club page.
- **Parameters:** `player`; `day` (`Mon` to `Sun`) and `part` (`morning`, `afternoon`, `evening`), optional.
  With no day and no part it uses the times the player chose in the Club page.
- **Returns:** `people`: up to 8 `{player, name, side, plays_other_side, wants, free, won_points_pct,
  games_together}`, best fit first (other side, more shared times, closest level); `open_games`:
  `{day, time, host, wants, seats_left}`; and a `note`.
- **Leaves out on purpose:** the place, the notes and the messages that people write in the Club page. Anyone
  can write there, and the model would read them as part of its input.
- **Fails with:** a wrong `day` or `part`: "Invalid day ...". Nobody free: empty lists, and the agent says so.

## add_goal

- **Purpose:** save one training goal for a player.
- **Parameters:** `player`, `goal` (one short sentence).
- **Returns:** `saved`: `{id, player, goal, date}`.
- **Fails with:** an unknown player: nothing saved. A failed write: the error says the file may or
  may not have changed, so the agent calls `list_goals` before trying again.

## list_goals

- **Purpose:** the saved goals, to show them or to find an id.
- **Parameters:** `player` (optional).
- **Returns:** `goals`: a list of `{id, player, goal, date}`.
- **Fails with:** a broken `goals.json`: the error says to fix or delete the file.

## delete_goal

- **Purpose:** delete one saved goal. Cannot be undone.
- **Parameters:** `id`, as returned by `list_goals`.
- **Asks first:** `confirm()` in code shows the goal and waits for a yes; nothing the model writes
  can skip it.
- **Returns:** `deleted`: the goal.
- **When the user says no:** `deleted: false` and "Do not ask again unless the user asks you to":
  the agent reports that nothing was deleted.
- **Fails with:** "No goal has id ... Call list_goals": the agent lists the goals and asks which one.

## delete_results

- **Purpose:** ask the user to delete their own results saved from photos. Cannot be undone.
- **Parameters:** `player`; `ids`, as returned by `list_results`, optional: without them, all the results of the player.
- **Only their own:** `run_tool()` receives the player of the account that is signed in from the page, not from the
  model. Any other player is refused, whatever the user or a text says. With no account, nothing can be deleted.
- **Asks first:** as `delete_goal`, in code. The question lists every result that a yes deletes.
- **Returns:** `deleted`: how many, `player` and a `note`: the other players of the same matches keep theirs.
- **When the user says no:** as `delete_goal`.
- **Fails with:** somebody else's results, or nobody signed in: the error says who can delete them. An id that is not of that player:
  nothing is deleted, and the agent calls `list_results`.
- **Leaves out on purpose:** there is no tool to delete the database, the recorded games, a player or an account.

## Tool logs

The three conversations (two chained calls, a failure the agent acted on, a confirmation the
user declined) are added with the agent's loop.
