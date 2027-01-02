# PadelBuddy

PadelBuddy is a virtual padel coach. A match leaves a player with a lot of numbers, and we wanted an app that says what
they mean: what the player does well, what to practise next, and who they play best with.

**Open the app: <https://padelbuddy-nova.streamlit.app>**

If nobody has opened it for a while, the app goes to sleep. Click the button on the page to wake it up, and give it a
moment.

Capstone Project, NOVA IMS, 2026-2027. Afonso Lince and Lourenço Lima.

## What it does

In the menu, Players and Matches are under **Stats**, and Club and Results are under **Play**.

| Page | What it is for |
|---|---|
| Welcome | The first page without an account: create one, sign in, or look around first |
| Start | Three short steps after creating an account: the side of the court, the usual times and what to open first. They can be skipped, and what was already chosen in Club comes filled in |
| Home | The season in numbers and the leading players. With an account, also what there is to do: the next game, what to practise and the last match |
| Players | One player: where they hit the ball, strong and weak shots, playing style, season, partners, and a report in PDF to download |
| Matches | One match: the score set by set, what separated the two teams, each player's numbers, and a short report written by the AI |
| Club | Open games to join, the result after a game, when each player is free, who to play with, a chat, and friends invited by link. Writing needs an account |
| Coach | A conversation with an AI coach that looks up the statistics, prepares a plan against an opponent and saves training goals. With an account, it also keeps your game plans and your conversations |
| Results | Reads a photo or PDF of match results, checks the score, and saves it after you confirm, for everyone on it or for one player. Tournaments show their groups and draw, and leagues their table |
| Profile | Choose which player you are, and the other pages open on that player. With an account, you choose only once, and that player is only yours. Until then, you can change your name |
| Points | The points won with the tours, the games in Club and the results, and the prizes to choose with them. Needs an account, and only that person sees them |
| Friend | Opens with a friend's link: say yes, and the two are friends in Club |
| About | What the app is for, how to start, and who made it |
| Privacy | What the app keeps about a person, who else handles it, and how to have it deleted. Linked at the end of most pages |
| Terms | What a person accepts to have an account. Linked in the same places |
| Agree | Asks to accept the terms, the first time with Google or when an account is from before them |

Questions to try in Coach:

- What should Marco Pires practise?
- Who does he play best with?
- How can he beat Rui Prata?
- Who can he play with on Thursday evening?
- Save a goal for him: fewer errors on the backhand volley.
- Delete that goal. (The app asks you to confirm.)
- How can I beat Rui Prata? Then: save that plan for Saturday. (Saving a plan needs an account.)

The **?** at the top of the main pages answers questions about that page. Players, Matches, Club, Coach and Results also
have a short tour. **Report a problem**, at the end of most pages, sends the team a problem or an idea.

To try Results, there are nineteen files in `examples/results/`, and the README there says what should happen with each
one. We made some of them bad on purpose. `hidden_text.pdf` hides an order to the AI in white letters, `wrong_score.jpg`
has a score that is not possible, and nobody can read `too_blurred.jpg`. Others have nothing to do with padel, like
`monkey.jpg`.

## Set up on your computer

You need [uv](https://docs.astral.sh/uv/), which also installs Python 3.12, and an Anthropic API key.

1. Get the code and the packages:

   ```bash
   git clone https://github.com/loulima240/capstone-projct.git
   cd capstone-projct
   uv sync
   ```

   If Windows shows `os error 396`, which can happen with OneDrive, use `uv sync --link-mode=copy`.

2. Copy `.env.example` to a new file called `.env`, and paste your key after `ANTHROPIC_API_KEY=`.

3. Add the games. They are in our MongoDB database and not in this repository, so paste the address of the database
   after `MONGODB_URI=` in `.env`. The address has a password in it, so we give it in private to whoever evaluates the
   project.

   Without the games you can still run the tests, open About and read photos in Results. Home, Players, Matches, Club
   and Profile will not work, and the coach cannot answer about players.

   It is the same database that the online app uses, so a goal, a result or an account that you save on your computer
   also appears online.

   Only for the team: when the games in MongoDB change, run `uv run python -m padelbuddy.data save` to count the points
   and shots again, and restart the app.

4. Check the setup. It says `ALL GOOD` at the end, or what is missing:

   ```bash
   uv run python check_setup.py
   ```

   To see the tables of the games too, run `uv run python -m padelbuddy.data`.

5. Start the app:

   ```bash
   uv run streamlit run app.py
   ```

### Settings

They go in `.env`. The app needs `ANTHROPIC_API_KEY` and `MONGODB_URI`. The others are optional.
`padelbuddy/config.py` explains each one, except the last,
which only the tests read.

| Variable | What it does |
|---|---|
| `ANTHROPIC_API_KEY` | The key for the model |
| `MODEL` | Another Claude model. Empty means `claude-haiku-5-5` |
| `MONGODB_URI` | The games, and everything that people save, in MongoDB. Empty: there are no games, and the rest is kept in files in `data/` |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | Both together turn tracing on |
| `LANGFUSE_BASE_URL`, `LANGFUSE_TRACING_ENABLED`, `LANGFUSE_TRACING_ENVIRONMENT` | Where traces go, a switch to turn them off, and a label for them |
| `TRACE_CONTENT` | `true` also records the text of the messages and the answers, and what the tools returned. Off by default |
| `MONGODB_TEST_URI` | The address of a MongoDB for one of the tests. Empty: that test is skipped |

Never commit `.env`. Git already ignores it.

### Accounts

Accounts with email and password work without any setup. A person accepts the terms of use to create one, and can delete
it in Profile.

The button "Continue with Google" needs a few more settings, and only shows when they are there. You need the id and the
secret of an OAuth client, which you create in the Google Cloud Console, in the part below. On your computer it goes in
the file `.streamlit/secrets.toml`, which stays out of Git, and online in the Secrets of Streamlit Cloud. `redirect_uri`
is the address of the app followed by `/oauth2callback`, and has to be the same here and in the Google Cloud Console.

```toml
[auth]
redirect_uri = "https://padelbuddy-nova.streamlit.app/oauth2callback"
cookie_secret = "a long random text"
client_id = "..."
client_secret = "..."
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

## Tests and evaluation

```bash
uv run ruff check .                     # code style
uv run pytest                           # tests, with no key and no network
uv run python -m padelbuddy.evaluate    # 70 questions to the real coach; needs the key and the games
uv run python -m padelbuddy.evaluate_photos    # reads 19 files; needs the key
```

The tests never touch the real database, even when `.env` has its address. One test needs a MongoDB, and it only runs
with an address in `MONGODB_TEST_URI`, where it uses a database of its own, `padelbuddy_test`.

In [`evals/RESULTS.md`](evals/RESULTS.md) we wrote what we measured. It also tells the story of one mistake of the
coach: how we found it, what its trace showed and what we changed.

[`notebooks/playing_styles.ipynb`](notebooks/playing_styles.ipynb) already has its results, so it can be read on GitHub.
To run it again, install the libraries for the charts with `uv sync --group notebooks`. It reads the games like the app
does.

Several modules can also be tried alone in the terminal, for example `uv run python -m padelbuddy.agent` to talk to
the coach. The last lines of each file say how.

## How it works

What happens when somebody writes to the coach:

1. `pages/coach.py` takes the message and `coach_page.py` gives it to the agent.
2. `agent.py` sends it to the model through `llm.py`, with the instruction and the list of tools.
3. The model asks for a tool. `tools.py` checks the arguments, runs it and returns numbers computed from the games.
4. The model asks for more tools, or writes the answer from those numbers.
5. The page shows the answer, with charts and the tools that were used, and `tracing.py` records what happened.

## How it is organised

| Path | What it holds |
|---|---|
| `app.py`, `pages/`, `web/` | The interface: the menu, the fifteen pages, and the HTML, CSS and JavaScript that draw them |
| `padelbuddy/*_page.py`, `*_summary.py`, `leaders.py`, `features.py` | The numbers and rules behind the pages, such as who may cancel a game in Club |
| `padelbuddy/match_report.py` | The report of a match in Matches: the AI writes it, and the code checks its numbers |
| `padelbuddy/agent.py`, `tools.py` | The coach: its loop and its tools |
| `padelbuddy/prompts.py` | The instructions the model reads, for the coach, the summary of a long conversation, photos and the report of a match |
| `padelbuddy/llm.py`, `documents.py`, `schemas.py` | The calls to the model, the reading of photos, and the checks on what was read |
| `padelbuddy/events.py` | The tournaments and leagues in Results: groups, tables and knockout draws, counted from the scores |
| `padelbuddy/accounts.py`, `friends.py`, `web/visitor.py` | Signing up and in, friends in Club, and who is visiting |
| `padelbuddy/data.py`, `store.py`, `names.py` | The games, what the users save (goals, results, accounts, Club), and the players' names |
| `padelbuddy/points.py` | The points each person wins, and the prizes they choose with them |
| `padelbuddy/feedback.py`, `web/feedback.py` | The window to report a problem, on every page; `uv run python -m padelbuddy.feedback` shows what people sent |
| `padelbuddy/report.py` | The player's report in PDF, with the numbers of the Players page |
| `padelbuddy/warm_up.py` | Reads the games when the app starts, so that the first page opens faster |
| `padelbuddy/config.py`, `tracing.py` | The settings, and the traces in Langfuse |
| `padelbuddy/evaluate.py`, `evaluate_photos.py`, `evals/` | The evaluations of the coach and of the reading of photos, and their results |
| `padelbuddy/styles.py`, `notebooks/playing_styles.ipynb` | The playing styles (clustering): the code the app uses, and the notebook that explains each choice |
| `tests/` | The tests |

More detail:

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): how the parts work together, and why we chose them.
- [`docs/TOOLS.md`](docs/TOOLS.md): what each of the coach's eighteen tools does, and three real conversations.
- [`docs/USER_GUIDE.pdf`](docs/USER_GUIDE.pdf): how to use the app, page by page and task by task.
- [`docs/TECHNICAL_GUIDE.pdf`](docs/TECHNICAL_GUIDE.pdf): how to keep the app running, change it and hand it over. Both
  guides are also in Word, to edit.

## How it is deployed

The app runs on [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud), from the
`main` branch, with `app.py` and Python 3.12. Each merge to `main` updates it. To deploy a copy:

1. In Streamlit Community Cloud, create an app from the repository, with branch `main`, file `app.py` and Python 3.12.
2. In the app's Secrets, write the same settings as in `.env`, each value in quotes and with no `[section]` above
   (`[auth]`, for Google, goes after them):

   ```toml
   ANTHROPIC_API_KEY = "..."
   MONGODB_URI = "..."
   LANGFUSE_PUBLIC_KEY = "..."
   LANGFUSE_SECRET_KEY = "..."
   LANGFUSE_TRACING_ENVIRONMENT = "production"
   TRACE_CONTENT = "false"
   ```

   The four Langfuse lines are only needed for tracing.

3. In MongoDB Atlas, under Network Access, allow `0.0.0.0/0`, because Streamlit has no fixed address. The database is
   then protected by its user and password, so use a strong password.

If a page shows an error right after an update, reboot the app from its menu in Streamlit.

## Good to know

- The coach is an AI and can make mistakes. The app says so on the page.
- You can look around without an account, but you need one to write in Club.
- Everyone who opens the app sees the same saved results, so don't save or write anything private. Only the player of a
  saved result, signed in, can correct or delete it, or the person who saved it, in the same visit.
- Goals, game plans and conversations with the coach are private. We save them only for people with an account, and in
  the app each person only sees their own. Without an account, a goal stays until the page is closed.
- The app sends no emails, so an address is not confirmed and a forgotten password cannot be recovered.
- We keep traces of the conversations to find out what went wrong when something fails, and to show them at the defence
  if needed. They don't have the text of the users, unless `TRACE_CONTENT` is `true`. On our Langfuse plan we can see
  them for 30 days. After that Langfuse hides them, but does not delete them. On 31 July 2027, after the project ends,
  we delete all of them.
- We pay for each message to the coach, about 0.1 US cents on average. One conversation of eight messages cost 1 cent
  ([`evals/RESULTS.md`](evals/RESULTS.md)). The prices, and the date when we read them, are in `padelbuddy/config.py`.
  In the terminal, `uv run python -m padelbuddy.agent` shows what the conversation cost so far, and the evaluation shows
  the average cost of a question. In Langfuse, the trace of each message has its cost.
- The classes use Google Gemini. This project uses the Anthropic API, agreed with the instructor.
- The project started from the course template and follows the examples from the classes. Part of the structure comes
  from the professor's [expense-agent](https://github.com/mb-cardoso/expense-agent), mainly in `agent.py`, `llm.py`,
  `tools.py`, `tracing.py` and `store.py`. The court in 3D uses the [three.js](https://threejs.org) library, and the
  letters are [Archivo](https://github.com/Omnibus-Type/Archivo), with its licence in `web/fonts/`.
