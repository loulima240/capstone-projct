"""
Gets the app ready as soon as it starts, in the background: reads the tables, works out the newest match and
the player who opens first, and loads the libraries of the agent. The first visitor waits less for each page.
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
    except Exception as error:  # nothing is lost: the page that needs it tries again and says what is wrong
        print(f"The app could not be made ready in the background ({type(error).__name__}).")


@cache  # once per run of the app, not once per visitor
def start():
    Thread(target=run, daemon=True).start()
