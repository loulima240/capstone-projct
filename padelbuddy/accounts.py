"""
The accounts, with signing up, signing in and which player each account is.
We never save a password, only its scrypt hash, and each password has its own salt. The browser keeps a
random token to stay signed in for 30 days, and we only save the hash of the token.
"""
import datetime
import hashlib
import hmac
import secrets
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, ValidationError

from padelbuddy import names, store

# The version of the terms in web/terms.js. When it changes, everybody who has an account is asked again.
TERMS = "1 January 2027"
STAYS = datetime.timedelta(days=30)
WRONG = 5  # wrong passwords in a row before the account has to wait
WAIT = datetime.timedelta(minutes=5)

Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=200,
                                         pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")]
WORDS = {"name": "A name has 3 to 40 letters.", "email": "Check the email address.",
         "password": "A password has 8 to 100 characters.",
         "agree": "To create an account, accept the terms of use."}


class SignIn(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=8, max_length=100)]


class NewName(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=40)]


class SignUp(SignIn, NewName):
    agree: Literal["yes"]  # the box in the form


class Problem(Exception):
    """Something is wrong. The text is the message for the page."""


def now():
    """Returns the time in UTC and without the zone, because MongoDB returns the times like that."""
    return datetime.datetime.now(datetime.UTC).replace(tzinfo=None)


def check(form, fields):
    try:
        return form(**fields)
    except ValidationError as error:
        raise Problem(WORDS[error.errors()[0]["loc"][0]]) from None


# ---------------------------------------------------------------- passwords and tokens

def hashed(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=5)
    return f"{salt}:{key.hex()}"


def same_password(password, saved):
    return hmac.compare_digest(hashed(password, saved.split(":")[0]), saved)


def token_hash(token):
    return hashlib.sha256(str(token).encode()).hexdigest()


def new_session(email):
    """Creates the token that the browser keeps."""
    token = secrets.token_urlsafe(32)
    store.make_accounts().add_session({"token": token_hash(token), "email": email, "until": now() + STAYS})
    return token


# ---------------------------------------------------------------- the terms of use

def accepted():
    """Returns what we save when a person accepts the terms, which is the version and the date."""
    return {"terms": TERMS, "terms_at": now()}


def has_agreed(account):
    """Checks if this person accepted the terms as they are now. The accounts from before the terms
    existed have nothing saved, so they are asked too."""
    return account.get("terms") == TERMS


def agree(account):
    """The person has an account and now accepts the terms."""
    accounts = store.make_accounts()
    known = accounts.by_email(account["email"])
    if known is None:
        raise Problem("This account was deleted.")
    yes = accepted()
    accounts.change(account["email"], yes)
    return {**known, **yes}


# ---------------------------------------------------------------- signing up and in

def name_taken(name):
    """Checks if somebody already has this name, and 'ines' and 'Inês' count as the same. The name of a
    player of the games data is free until an account has it, and who signs up with that name becomes that
    player."""
    accounts = store.make_accounts()
    taken = accounts.players()
    if names.code(name) in names.NAMES:
        return names.code(name) in taken
    taken += accounts.names()  # also the name that someone had before saying which player they are
    taken += [person["player"] for person in store.make_club().people()]
    return names.simple(name) in [names.simple(names.name(player)) for player in taken]


def create(email, name, password):
    """Creates an account. If a player of the games data has that name, the account is that player. If
    not, it is a new player with that name. We only call this after the person accepted the terms."""
    player = names.code(name)
    name = names.name(player)
    account = {"email": email, "name": name, "player": player, "password": password, "wrong": 0,
               **accepted()}
    if not store.make_accounts().add(account):
        raise Problem("There is already an account with this email. Sign in instead.")
    store.make_club().save_person(player, {})
    return {**account, "new": True}  # "new" is not saved, it only opens the first steps (pages/start.py)


def sign_up(fields):
    form = check(SignUp, fields)
    if name_taken(form.name):
        raise Problem(f"There is already a player called {form.name}. Add a surname.")
    return create(form.email, form.name, hashed(form.password))


def sign_in(fields):
    form, accounts = check(SignIn, fields), store.make_accounts()
    account = accounts.by_email(form.email)
    if account and account["wrong"] >= WRONG and now() - account["wrong_at"] < WAIT:
        raise Problem("Too many wrong passwords. Wait five minutes and try again.")
    if not account or not account["password"] or not same_password(form.password, account["password"]):
        if account:
            accounts.count_wrong(form.email, now())
        raise Problem("The email or the password is wrong.")
    if account["wrong"]:
        accounts.change(form.email, {"wrong": 0})
    return account


def exists(email):
    return store.make_accounts().by_email(email.lower()) is not None


def with_google(email, name):
    """Google already checked who this is. If it is the first time, we create the account, and visitor.py
    asks the person to accept the terms before that."""
    email, accounts = email.lower(), store.make_accounts()
    account = accounts.by_email(email)
    if account and account["password"]:
        # Until now nobody had proved that the person who chose this password owns the email.
        accounts.change(email, {"password": None})
        accounts.end_sessions(email)
        account["password"] = None
    if account:
        return account
    name = (name or email.split("@")[0]).strip()[:36]
    free, number = name, 2
    while len(free) < 3 or name_taken(free):
        free, number = f"{name} {number}", number + 1
    return create(email, free, None)


def back(token):
    """Returns the account of a browser that is still signed in, or None."""
    accounts = store.make_accounts()
    session = accounts.session(token_hash(token))
    if session is None or session["until"] < now():
        return None
    return accounts.by_email(session["email"])


def sign_out(token):
    store.make_accounts().end_session(token_hash(token))


def delete(account):
    """Deletes the account and everything written with it, which includes the sessions, the Club, the
    friends, the points, the game plans, the conversations with the coach, and the goals of a player who
    only exists here. The goals and results of a recorded player are about the games data, so they stay."""
    store.make_accounts().delete(account["email"])
    store.make_club().remove(account["player"])
    store.make_friends().remove(account["player"])
    store.make_points().remove(account["player"])
    store.make_plans().remove(account["player"])
    store.make_chats().remove(account["player"])
    if account["player"] not in names.NAMES:
        goals = store.make_goals()
        for goal in goals.all_goals():
            if goal["player"] == account["player"]:
                goals.delete_goal(goal["id"])


# ---------------------------------------------------------------- which player the account is

def free_players(players):
    """Returns the players of the games data that have no account yet."""
    taken = store.make_accounts().players()
    return [player for player in players if player not in taken]


def looks_like(account):
    """Returns the recorded player that this person may be, or None, so that we can ask them. We check if
    the player's name is inside the person's full name, so 'Afonso Lince Fernandes' may be 'Afonso Lince'.
    We only ask once."""
    if account["player"] in names.NAMES or account.get("asked"):
        return None
    words = set(names.simple(account["name"]).split())
    alike = [player for player, name in names.NAMES.items() if words >= set(names.simple(name).split())]
    free = free_players(alike) if alike else []
    return free[0] if free else None


def not_them(account):
    """The person said that they are not that player."""
    store.make_accounts().change(account["email"], {"asked": True})
    return {**account, "asked": True}


def play_as(account, player):
    """The person says which player of the games data they are. They can only do it once, because an account
    is always the same player, and each player can only belong to one account. We read the account again,
    because it may have changed in another tab."""
    accounts = store.make_accounts()
    now, player = accounts.by_email(account["email"]), names.code(player)
    if now is None:
        raise Problem("This account was deleted.")
    old = now["player"]
    if old in names.NAMES:
        raise Problem(f"Your account is already {names.name(old)}, and that cannot change.")
    if player not in names.NAMES:
        raise Problem("Choose a player from the list.")
    if not accounts.change(account["email"], {"player": player, "asked": True}):
        raise Problem(f"Another account is already {names.name(player)}.")
    take_along(old, player)
    return {**account, "player": player, "asked": True}


def take_along(old, new):
    """What the person saved as the player `old` goes with them to `new`."""
    for records in (store.make_club(), store.make_friends(), store.make_goals(), store.make_results(),
                    store.make_points(), store.make_plans(), store.make_chats()):
        records.rename(old, new)


def change_name(account, name):
    """Changes the name of someone without recorded matches. They are saved by name, so everything they
    have here goes to the new one. The names written in the saved results don't change, because they are what
    the sheet said. A recorded player always has the name of names.py."""
    accounts, name = store.make_accounts(), check(NewName, {"name": name}).name
    now = accounts.by_email(account["email"])
    if now is None:
        raise Problem("This account was deleted.")
    old = now["player"]
    if old in names.NAMES:
        raise Problem("The name of a recorded player cannot change.")
    if names.code(name) in names.NAMES:
        raise Problem(f"{names.name(names.code(name))} is a recorded player. "
                      "If it is you, choose Find me in the matches.")
    if name == old:
        return now
    # the person can also correct only the accents or the capital letters of their own name
    if names.simple(name) != names.simple(old) and name_taken(name):
        raise Problem(f"There is already a player called {name}. Add a surname.")
    if not accounts.change(account["email"], {"player": name, "name": name}):
        raise Problem(f"There is already a player called {name}. Add a surname.")
    take_along(old, name)
    return {**account, "player": name, "name": name}
