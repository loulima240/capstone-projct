"""
Prepares the app in the background as soon as it starts, so that the first visitor waits less. It reads the
tables, prepares the newest match and the player who opens first, and loads the libraries of the agent.
"""
from functools import cache
from threading import Thread


def run():
    try:
        from padelbuddy import features, leaders, match_page, player_page

        leaders.table()
        match_page.page_data(match_page.match_rows()[0]["id"])
        player_page.page_data(features.table("jogadores")["jogador"].value_counts().index[0])
        from padelbuddy import coach_page, documents, tracing  # noqa: F401  only to have them loaded
    except Exception as error:  # not a problem, the page that needs it tries again and shows the error
        print(f"The app could not be made ready in the background ({type(error).__name__}).")


@cache  # once per run of the app, not once per visitor
def start():
    Thread(target=run, daemon=True).start()
