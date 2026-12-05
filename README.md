# HouseAssistant

Capstone Project, NOVA IMS, 2026-2027. Afonso Lince and Lourenço Lima.

One place to run a shared home: chores, shared expenses, shopping list, a shared
calendar and a restricted area for the domestic worker, all usable by talking to
an agent that also reads receipts, bills and statements. The interface is in
European Portuguese.

**State:** step 0 of the plan. The app starts and shows every page; the pages
are placeholders until their step.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) once.
2. `uv sync` installs Python 3.12 and the pinned packages.
3. Copy `.env.example` to `.env` and paste your Anthropic key into `ANTHROPIC_API_KEY`.
4. `uv run python check_setup.py` until every line says OK.

## Running

```bash
uv run python hello_ai.py          # one API call, nothing around it
uv run streamlit run app.py        # the web app
uv run pytest                      # tests, no key and no network
uv run ruff check .                # lint
```

## Layout

| Path | What it holds |
|---|---|
| `app.py` | Streamlit entry: page setup and navigation |
| `pages/` | One file per page; they show, they decide nothing |
| `houseassistant/config.py` | Model, key, limits. The only module that reads the environment |
| `houseassistant/texts.py` | Every text the interface shows, in PT-PT |
| `tests/` | pytest and Streamlit AppTest |

The agent (`llm.py`, `agent.py`, `tools.py`, `service.py`), the records
(`store.py`), the domain (`money.py`, `chores.py`, `documents.py`) and tracing
(`tracing.py`) arrive in the next steps.

## About the technical choices

The classes use Google Gemini; this project calls the Anthropic API, agreed with
the instructor. `config.MODEL` is the only place the model id is written.
