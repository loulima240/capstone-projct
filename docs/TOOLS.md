# Tools

The coach's twelve tools, in `padelbuddy/tools.py`. `run_tool()` is the only place they run: an
unknown tool, invalid arguments or an exception come back as an `error` result the agent can
act on, never as a crash. The games are only read. The training goals and
the saved results live in MongoDB, or in `data/goals.json` and `data/results.json` without it.

| Tool | Writes | Safe to repeat | Asks the user first |
|---|---|---|---|
| `list_players` | no | yes | no |
| `player_shots` | no | yes | no |
| `player_movement` | no | yes | no |
| `player_partners` | no | yes | no |
| `player_opponents` | no | yes | no |
| `head_to_head` | no | yes | no |
| `pair_results` | no | yes | no |
| `list_results` | no | yes | no |
| `who_can_play` | no | yes | no |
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

## list_results

- **Purpose:** the match results the user saved from photos in the Results page.
- **Parameters:** `player`: a code, a full name, or the name of a new player, who has no games recorded.
- **Returns:** `results`: a list of `{id, player, name, event, date, round, partner, opponents, score, won}`,
  with `won` and `lost`, the totals, and a `note`: scores only, never mixed with the statistics of the games.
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

## Tool logs

Three real conversations with the coach in the terminal, on 28 December 2026, with `claude-haiku-5-5` and the games in
MongoDB. The lines in brackets are the calls: the tool, its arguments and what it returned. `...` marks where a long
result or answer was cut; the rest is as it came.

### Two chained calls

The second call needs the first: the coach only knows who the opponent is after reading `player_opponents`.

```text
you > Who does Marco Pires lose to most, and how can he beat that player?
  [player_opponents] {"player": "Marco Pires"} -> {"player": "Marco Pires", "overall": {"games": 72,
      "won_games": 33, "won_points_pct": 49.4}, "opponents": [... {"opponent": "P69", "name": "Ricardo Barros",
      "games": 10, "won_games": 0, "won_points_pct": 40.7, "opponent_level_pct": 54.7}, ...]}
  [head_to_head] {"player": "Marco Pires", "opponent": "Ricardo Barros"} -> {"player": "Marco Pires",
      "opponent": "Ricardo Barros", "record": {"games": 10, "won_games": 0, "won_points_pct": 40.7}, "games": [...],
      "player_shots": {...}, "opponent_shots": {...}}
ai  > **Ricardo Barros** is the player Marco loses to most. He has never won a game against him: 0 wins in 10 games,
      and Marco wins only 40.7% of points. ...

      **How to beat him** (advice based on the data, not something the games proved):

      1. **Attack Ricardo's backhand volley.** It is his most error-prone shot, with 7.3% errors across 2,002 shots.
         Keep the ball at his backhand side at the net to push him into that shot.
      ...
```

### A failure the agent acted on

The code does not exist. The tools return an `error` that names `list_players`; the coach calls it, sees that no code
fits, and asks instead of inventing an answer.

```text
you > What should P95 practise?
  [player_shots] {"player": "P95"} -> {"error": "There is no player P95. Nothing was read. Call list_players to see
      the players' codes and names."}
  [player_movement] {"player": "P95"} -> {"error": "There is no player P95. Nothing was read. Call list_players to see
      the players' codes and names."}
  [list_players] {} -> {"players": [{"player": "P01", "name": "Lourenço Lima", "usual_side": "left", "games": 54, ...
ai  > I can't find a player with the code P95. The club list runs from P01 to P80. Could you check the code, or give me
      the player's name? ...
```

### A confirmation the user declined

The question comes from `confirm()`, in code, and the answer was `n`, given by the script that recorded the
conversation. The goal is still saved. The coach reports that nothing was deleted, but says "the system" declined when
the tool said it was the user.

```text
you > Save a goal for Marco Pires: fewer errors on the backhand volley.
  [add_goal] {"player": "Marco Pires", "goal": "Reduce errors on the backhand volley."} -> {"saved": {"player": "P07",
      "name": "Marco Pires", "id": 1, "goal": "Reduce errors on the backhand volley.", "date": "2026-12-28"}}
ai  > I saved the goal for Marco Pires (P07): "Reduce errors on the backhand volley." It's goal number 1 in his list.
you > Delete that goal.
  [list_goals] {"player": "Marco Pires"} -> {"goals": [{"player": "P07", "name": "Marco Pires", "id": 1,
      "goal": "Reduce errors on the backhand volley.", "date": "2026-12-28"}]}
  Delete goal 1 of Marco Pires: Reduce errors on the backhand volley? [y/n] n
  [delete_goal] {"id": 1} -> {"deleted": false, "reason": "The user declined. Nothing was deleted. Do not ask again
      unless the user asks you to."}
ai  > The goal was not deleted. The system declined the request, so "Reduce errors on the backhand volley." is still
      saved as goal 1 for Marco Pires.
```
