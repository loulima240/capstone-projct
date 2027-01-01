"""
The points that a person wins by using the site, and the prizes they can choose with them.
Only someone with an account has points, and the site shows them only to that person. Each row that we save
is something they won, or a prize they chose, which has negative points. The balance is the sum of the rows.
The values and the prizes are the constants below, so they are easy to change. If a value changes, the rows
already saved keep the old one.
"""
import datetime
import sys
from zoneinfo import ZoneInfo

from padelbuddy import store

TOUR = 10  # for each tour seen to the end, only the first time
ALL_TOURS = 20  # extra, for seeing them all
OPEN = 20  # for opening a game in Club, once a day
JOIN = 15  # for taking a seat in a game of somebody else, once a day
RESULT = 10  # for writing the result of a game, once for each game

TOURS = ("Club", "Coach", "Results", "Players", "Matches")  # the pages that have a tour in web/tours.js
# New looks for the card in Profile. The colours are in web/style.css, as look-grass and so on.
CARDS = {"grass": ("Grass court", 20), "night": ("Night game", 40), "clay": ("Clay court", 60),
         "gold": ("Match ball", 100)}
# These offers are only examples, because no club or shop gives them yet, and the page says so. They cost
# more than the cards, so that they take some weeks of games.
OFFERS = {"game": ("10% off your next game", 300), "shop": ("5 euros in a padel shop", 500),
          "balls": ("A free can of balls", 750), "court": ("A free hour of court", 1200)}
PRIZES = {**CARDS, **OFFERS}
FIRST_LOOK = "blue"  # the look of every card at the start, which is free


def today():
    """Returns the day in Portugal, because the server can be in another time zone."""
    return str(datetime.datetime.now(ZoneInfo("Europe/Lisbon")).date())


def rows(player):
    return store.make_points().rows(player)


def balance(player):
    return sum(row["points"] for row in store.make_points().rows(player))


# ---------------------------------------------------------------- winning points

def win(player, what, points, **more):
    """Saves the points, unless the player already has a row with the same `what`."""
    store.make_points().add({"player": player, "what": what, "points": points, "day": today(), **more})


def saw_tours(player, pages):
    """The browser says which tours the person saw to the end."""
    for page in TOURS:
        if page in pages:
            win(player, f"tour {page}", TOUR)
    if tours_seen(player) == list(TOURS):
        win(player, "all tours", ALL_TOURS)


def tours_seen(player):
    seen = [row["what"] for row in store.make_points().rows(player)]
    return [page for page in TOURS if f"tour {page}" in seen]


def opened_game(player, game):
    # the day is part of `what`, so a second game on the same day gives nothing
    win(player, f"open {today()}", OPEN, game=game)


def joined_game(player, game):
    win(player, f"join {today()}", JOIN, game=game)


def wrote_result(player, game):
    win(player, f"result {game}", RESULT)


def left_game(player, game):
    """The player left the game, or cancelled it, so the points of that game go back. Without this, someone
    could open and cancel games just to win points."""
    store.make_points().take_back(player, game)


# ---------------------------------------------------------------- choosing prizes

def owned(player):
    """Returns the prizes that the player already has."""
    chosen = [row["what"] for row in store.make_points().rows(player)]
    return [prize for prize in PRIZES if f"prize {prize}" in chosen]


def choose(account, prize):
    """Exchanges points for a prize. If it is a look, the card gets it. Returns a message for the page if
    something is wrong, or None."""
    player, points = account["player"], store.make_points()
    if prize not in PRIZES:
        return "Choose a prize from the list."
    name, cost = PRIZES[prize]
    missing = cost - balance(player)
    if missing > 0:
        return f"Almost there: {missing} more points and {name} is yours."
    if not points.add({"player": player, "what": f"prize {prize}", "points": -cost, "day": today()}):
        return f"{name} is already yours."
    if balance(player) < 0:  # another tab chose a prize at the same time
        points.delete(player, f"prize {prize}")
        return "Your points were used in another tab. Reload the page to see them."
    return wear(account, prize) if prize in CARDS else None


def wear(account, look):
    """Changes the look of the card, to one of the player's prizes or to the first one."""
    if look != FIRST_LOOK and look not in set(owned(account["player"])) & set(CARDS):
        return "Choose a card that is yours."
    store.make_accounts().change(account["email"], {"look": look})
    return None


# ---------------------------------------------------------------- the page

def news(player, before):
    """Returns what the small window in the corner says after the player did something, or None if their
    points are the same. `before` has the player's rows from before that."""
    now = rows(player)
    change = sum(row["points"] for row in now) - sum(row["points"] for row in before)
    if not change:
        return None
    new = [in_words(row["what"]) for row in now if row not in before]
    return {"change": change, "why": ", ".join(new) or "The points of that game went back",
            "balance": max(0, balance(player))}


def in_words(what):
    """'tour Club' -> 'Tour of Club', for the list of what the player did."""
    kind, _, rest = what.partition(" ")
    if kind == "prize":
        name = PRIZES[rest][0] if rest in PRIZES else "A prize"
        return f"{name} (example)" if rest in OFFERS else name
    return {"tour": f"Tour of {rest}", "all": "All the tours", "open": "Opened a game",
            "join": "Took a seat in a game", "result": "Wrote a result"}[kind]


def page_data(account):
    """Without an account, the page only shows how to win points and the prizes."""
    player = account["player"] if account else None
    rows = store.make_points().rows(player) if account else []
    mine = owned(player) if account else []
    return {
        "balance": sum(row["points"] for row in rows) if account else None,
        "values": {"tour": TOUR, "all": ALL_TOURS, "open": OPEN, "join": JOIN, "result": RESULT},
        "seen": tours_seen(player) if account else [],
        "look": account.get("look", FIRST_LOOK) if account else FIRST_LOOK,
        "first": FIRST_LOOK,
        "cards": [{"key": key, "name": name, "cost": cost, "mine": key in mine}
                  for key, (name, cost) in CARDS.items()],
        "offers": [{"key": key, "name": name, "cost": cost, "mine": key in mine}
                   for key, (name, cost) in OFFERS.items()],
        "rows": [{"text": in_words(row["what"]), "day": row["day"], "points": row["points"]}
                 for row in reversed(rows)],
    }


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.points P52
    for row in store.make_points().rows(sys.argv[1]):
        print(f"{row['day']}  {row['points']:+4}  {in_words(row['what'])}")
    print(f"Balance: {balance(sys.argv[1])}")
