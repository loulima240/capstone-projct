# PadelBuddy

Capstone Project, NOVA IMS, 2026-2027. Afonso Lince and Lourenço Lima.

A virtual coach for padel. From recorded games it analyses how players and
pairs perform (technique, tactics, patterns) and answers questions about them,
grounded in statistics computed from the data. The interface is in English.

**State:** the app starts and shows every page; the pages are placeholders
until their step.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) once.
2. `uv sync` installs Python 3.12 and the pinned packages.
3. Copy `.env.example` to `.env` and paste your Anthropic key into `ANTHROPIC_API_KEY`.
4. The games data is in MongoDB (set `MONGODB_URI` in `.env`). Without MongoDB, copy
   `padel_games.xlsx` into `data/` instead. It stays out of Git.
   When the games in MongoDB change, run `uv run python -m padelbuddy.data save` to count the shots again.
5. `uv run python check_setup.py` until every line says OK.

### Accounts

Accounts with email and password work without any setup: they are kept in MongoDB (`accounts`, `sessions`), or
in `data/accounts.json` without it. "Continue with Google" shows only when the secrets of the app have the part
below, with the id and the secret of an OAuth client made in the Google Cloud Console. On your computer it is
`.streamlit/secrets.toml`, which stays out of Git; online, the Secrets of Streamlit Cloud. `redirect_uri` has
to be the address of the app followed by `/oauth2callback`, the same here and in the Google Cloud Console.
Who has an account can delete it in Profile: the email, the password hash and what they wrote in the Club go.

```toml
[auth]
redirect_uri = "https://padelbuddy-nova.streamlit.app/oauth2callback"
cookie_secret = "a long random text"
client_id = "..."
client_secret = "..."
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

## Running

```bash
uv run python hello_ai.py          # one API call, nothing around it
uv run python -m padelbuddy.data   # the four tables and their columns
uv run python -m padelbuddy.features  # the tables with their computed columns
uv run python -m padelbuddy.tools  # each tool once, on the games data
uv run python -m padelbuddy.llm    # a two-message conversation through llm.py
uv run python -m padelbuddy.agent  # chat with the coach in the terminal, with the tools
uv run streamlit run app.py        # the web app
uv run pytest                      # tests, no key and no network
uv run ruff check .                # lint
```

## Layout

| Path | What it holds |
|---|---|
| `app.py` | Streamlit entry: page setup and navigation |
| `pages/` | One file per page; they show, they decide nothing |
| `web/` | How the pages look: `draw.py` puts our HTML, CSS and JavaScript inside Streamlit; `court.js` is the court in 3D, with the three.js library |
| `padelbuddy/*_page.py` | What each page shows or does, without Streamlit, so it can be tested |
| `padelbuddy/club_page.py` | The Club page: open games, when each player is free, who to play with and the chat |
| `padelbuddy/accounts.py` | Signing up and in, and which player each account is; `web/visitor.py` keeps it during the visit |
| `padelbuddy/feedback.py` | What people report about the site; `uv run python -m padelbuddy.feedback` shows it |
| `padelbuddy/report.py` | The player's report in PDF, to download from the Players page; its letters are in `web/fonts/` |
| `padelbuddy/config.py` | Model, key, limits. The only module that reads the environment |
| `padelbuddy/data.py` | The only module that reads the games data (four tables, pandas) |
| `padelbuddy/agent.py` | The coach: its instruction and the loop that calls the tools |
| `padelbuddy/features.py` | Columns computed from the tables: points, winners, teams, last shots |
| `padelbuddy/tools.py` | The coach's tools and `run_tool()`; contracts in `docs/TOOLS.md` |
| `padelbuddy/llm.py` | The only module that imports the Anthropic SDK; keeps each conversation by reply id |
| `tests/` | pytest and Streamlit AppTest |

## About the technical choices

The classes use Google Gemini; this project calls the Anthropic API, agreed with
the instructor. `config.MODEL` is the only place the model id is written.
