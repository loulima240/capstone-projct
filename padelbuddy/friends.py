"""
Friends in the Club, with a personal link to invite people and a sign of who is online.
When someone opens the link and says yes, the two players become friends. There are no requests to accept.
Only friends can see that a player is online, which means they used the site in the last two minutes.
"""
import datetime
import secrets

from padelbuddy import store
from padelbuddy.accounts import now

WORKS = datetime.timedelta(days=8)  # we show the same link for a day, so it works for 7 days or more
SAME_LINK = datetime.timedelta(days=1)
ONLINE = datetime.timedelta(minutes=2)


def link_code(player):
    """Returns the code of the player's link. There is a new one each day, and the ones already sent still
    work."""
    links = store.make_friends()
    code = links.newest_link(player, now() + WORKS - SAME_LINK)
    if code is None:
        code = secrets.token_urlsafe(9)
        links.add_link({"code": code, "player": player, "until": now() + WORKS})
    return code


def host(code):
    """Returns who sent this link, or None if it is too old or doesn't exist."""
    link = store.make_friends().link(str(code))
    return link["player"] if link and link["until"] > now() else None


def accept(code, player):
    """The player said yes to a link. Returns the new friend, or None."""
    friend = host(code)
    if friend is None or friend == player:
        return None
    store.make_friends().add(friend, player)
    return friend


def here(player):
    """Saves that the player is using the site now."""
    store.make_friends().see(player, now())


def of(player):
    """Returns the friends of a player, as {friend: True if they are online}."""
    records = store.make_friends()
    friends = records.friends(player)
    seen = records.seen(friends)
    return {friend: friend in seen and now() - seen[friend] < ONLINE for friend in friends}
