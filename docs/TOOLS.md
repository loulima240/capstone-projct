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
| `add_goal` | yes | no: a second call saves a second goal | no |
| `list_goals` | no | yes | no |
| `delete_goal` | yes | yes: ids are never reused | yes |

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
  everyone's; the highest is the shot the player does worst compared with their own others).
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
- **Returns:** `games`, `overall` (the player's own record) and `opponents`: per opponent
  `{opponent, name, games, won_games, won_points_pct, opponent_overall_won_points_pct}`, most games first. The
  first three numbers are the player's; the last one says how strong the opponent is against everyone.
- **Fails with:** an unknown player, as above.

## head_to_head

- **Purpose:** how one player does against one opponent, and what to do to beat them.
- **Parameters:** `player`, `opponent`.
- **Returns:** `record_of_the_player`; `overall` (side and record of each); `games`: per game the date, both
  partners, who won and the share of points; `errors_and_winners`: of each, in these games and in all of theirs;
  `shots`: for each, `fewest_errors_on`, `most_errors_on` and `most_winners_with`, compared with all players.
- **How sure it is:** the record can rest on one or two games, so the number of games always comes with it. The
  shots come from all the games of each player, and only shots played at least 300 times count: this
  leaves out the serve and most often the smash, whose rates change by luck. The plan is the model's advice from these numbers.
- **Fails with:** an unknown player, as above; the same player twice: the agent asks who the opponent is. If the
  two never met, `games` is empty and the shots are still there: the agent says so and advises from them.

## pair_results

- **Purpose:** how two players do together on the same team, against how each does with others.
- **Parameters:** `player_a`, `player_b`.
- **Returns:** `together`, `<player_a>_with_other_partners`, `<player_b>_with_other_partners`, each
  `{games, won_games, won_points_pct}`. A game is won by the team that won more sets.
- **Fails with:** an unknown player, as above. Zero games together: `games: 0`; the agent says
  they have not played together.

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

## Tool logs

The three conversations (two chained calls, a failure the agent acted on, a confirmation the
user declined) are added with the agent's loop.
