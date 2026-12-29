"""
The accounts: who signs up, who signs in and which player each one is.
A password is never saved: only a scrypt hash of it, with a salt of its own. The browser keeps a random
token to stay signed in for 30 days, and here only the hash of the token is saved.
"""
import datetime
import hashlib
import hmac
import secrets
from typing import Annotated

from pydantic import BaseModel, StringConstraints, ValidationError

from padelbuddy import mail, names, store

STAYS = datetime.timedelta(days=30)
WRONG = 5  # wrong passwords in a row before the account waits
WAIT = datetime.timedelta(minutes=5)  # also between two codes for the same email
CODE_LASTS = datetime.timedelta(minutes=15)
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # of a code: no I, O, 0 or 1, which look alike
EASY = {  # among the first that somebody would try
    "password", "password1", "password12", "password123", "passw0rd", "12345678", "123456789", "1234567890",
    "87654321", "987654321", "0987654321", "qwertyui", "qwertyuiop", "qwerty12", "qwerty123", "1q2w3e4r",
    "1qaz2wsx", "abcd1234", "abc12345", "a1b2c3d4", "iloveyou", "sunshine", "princess", "football",
    "baseball", "superman", "trustno1", "letmein1", "welcome1", "benfica1904", "portugal", "palavrapasse",
    "padelbuddy", "padel123", "padel1234", "password2026", "password2027"}
NOBODY = f"{'0' * 32}:{'0' * 128}"  # a hash that no password has

# a comma or a < would make two addresses of one, when an email is sent
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=200,
                                         pattern=r"^\s*[^@\s,;:<>()\"]+@[^@\s,;:<>()\"]+\.[^@\s,;:<>()\"]+\s*$")]
Password = Annotated[str, StringConstraints(min_length=8, max_length=100)]
WORDS = {"name": "A name has 3 to 40 letters.", "email": "Check the email address.",
         "password": "A password has 8 to 100 characters.", "old": "Write the password you have now.",
         "code": "Write the code that is in the email."}


class Address(BaseModel):
    email: Email


class SignIn(Address):
    password: Password


class SignUp(SignIn):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=40)]


class ByCode(SignIn):
    code: Annotated[str, StringConstraints(min_length=1, max_length=40)]


class Change(BaseModel):
    old: Annotated[str, StringConstraints(max_length=100)] = ""  # empty: the account has no password yet
    password: Password


class Problem(Exception):
    """What is wrong, in words for the page."""


def now():
    """In UTC and without the zone, as MongoDB gives the times back."""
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


def refuse_easy(password, email, name):
    """Long is not enough: a password that is in every list, or that is the person's name, is a guess."""
    simple = names.simple(password)
    known = {*EASY, email, email.split("@")[0], names.simple(name), names.simple(name).replace(" ", "")}
    if simple in known or len(set(simple)) < 4:  # such as 11111111
        raise Problem("This password is too easy to guess. Try three or four words together.")


def right_password(email, password):
    """The account with this email, if this is its password, or None. After WRONG tries it has to wait."""
    accounts = store.make_accounts()
    account = accounts.by_email(email)
    if account and account["wrong"] >= WRONG and now() - account["wrong_at"] < WAIT:
        raise Problem("Too many wrong passwords. Wait five minutes and try again.")
    # an email without an account takes as long to answer as one with it
    if not same_password(password, account and account["password"] or NOBODY):
        if account:
            accounts.count_wrong(email, now())
        return None
    if account["wrong"]:
        accounts.change(email, {"wrong": 0})
    return account


def token_hash(token):
    return hashlib.sha256(str(token).encode()).hexdigest()


def new_session(email):
    """The token that the browser keeps."""
    token = secrets.token_urlsafe(32)
    store.make_accounts().add_session({"token": token_hash(token), "email": email, "until": now() + STAYS})
    return token


# ---------------------------------------------------------------- signing up and in

def name_taken(name):
    """If somebody already has this name, written in any way: 'ines' and 'Inês'. A player of the games data
    is free until an account has them: who signs up with that name is that player."""
    accounts = store.make_accounts()
    taken = accounts.players()
    if names.code(name) in names.NAMES:
        return names.code(name) in taken
    taken += accounts.names()  # who is now a recorded player may go back to their own name
    taken += [person["player"] for person in store.make_club().people()]
    return names.simple(name) in [names.simple(names.name(player)) for player in taken]


def create(email, name, password):
    """A new account. Its player is the one of the games data with that name, or else a new one, by name.
    Without a password it comes from Google, which already confirmed that the email is theirs."""
    player = names.code(name)
    name = names.name(player)
    account = {"email": email, "name": name, "player": player, "password": password, "wrong": 0,
               "confirmed": password is None}
    if not store.make_accounts().add(account):
        raise Problem("There is already an account with this email. Sign in instead.")
    store.make_club().save_person(player, {})
    return account


def sign_up(fields):
    form = check(SignUp, fields)
    if name_taken(form.name):
        raise Problem(f"There is already a player called {form.name}. Add a surname.")
    refuse_easy(form.password, form.email, form.name)
    return create(form.email, form.name, hashed(form.password))


def sign_in(fields):
    form = check(SignIn, fields)
    if account := right_password(form.email, form.password):
        return account
    raise Problem("The email or the password is wrong.")


def with_google(email, name):
    """Google already checked who this is. The first time, it makes the account."""
    email, accounts = email.lower(), store.make_accounts()
    account = accounts.by_email(email)
    if account and account["password"] and not account.get("confirmed"):
        # nobody proved that the person who chose this password owns the email, and now somebody did
        accounts.change(email, {"password": None})
        accounts.end_sessions(email)
        account["password"] = None
    if account:
        if not account.get("confirmed"):
            accounts.change(email, {"confirmed": True})
        return account
    name = (name or email.split("@")[0]).strip()[:36]
    free, number = name, 2
    while len(free) < 3 or name_taken(free):
        free, number = f"{name} {number}", number + 1
    return create(email, free, None)


# ---------------------------------------------------------------- a new password

def save_password(account, password, confirmed):
    """The account with its new password. Every browser that was signed in has to sign in again."""
    refuse_easy(password, account["email"], account["name"])
    accounts = store.make_accounts()
    accounts.change(account["email"], {"password": hashed(password), "wrong": 0, "reset": None,
                                       "confirmed": confirmed})
    accounts.end_sessions(account["email"])
    return accounts.by_email(account["email"])


def change_password(account, fields):
    """In Profile. Who came with Google has no password yet, and chooses the first one."""
    form = check(Change, fields)
    if account["password"] and not right_password(account["email"], form.old):
        raise Problem("The password you have now is not that one.")
    return save_password(account, form.password, account.get("confirmed") or account["password"] is None)


def send_code(fields):
    """Emails a code to choose a new password. It does nothing, and says nothing, when no account has this
    email or when it got a code less than five minutes ago."""
    email, accounts = check(Address, fields).email, store.make_accounts()
    account = accounts.by_email(email)
    if account is None or (account.get("reset") and now() - account["reset_at"] < WAIT):
        return
    code = "".join(secrets.choice(LETTERS) for _ in range(8))
    try:
        mail.send(email, "Your PadelBuddy code", f"Hello {account['name']},\n\n"
                  f"Your code to choose a new password is {code[:4]}-{code[4:]}\n\n"
                  "It works once, in the next 15 minutes. If you did not ask for it, ignore this email: "
                  "your password stays the same.\n\nPadelBuddy, a student project at NOVA IMS")
    except OSError as error:
        print(f"The email could not be sent ({type(error).__name__}).")  # for the log, without the address
        raise Problem("The email could not be sent. Try again in a few minutes.") from None
    accounts.change(email, {"reset": hashed(code), "reset_at": now(), "reset_wrong": 0})


def use_code(fields):
    """The account with its new password. Who has the code can read the email, so the email is theirs."""
    form, accounts = check(ByCode, fields), store.make_accounts()
    account = accounts.by_email(form.email)
    code = "".join(letter for letter in form.code.upper() if letter.isalnum())  # with or without the -
    waiting = account and account.get("reset")
    if waiting and now() - account["reset_at"] < CODE_LASTS and account["reset_wrong"] < WRONG:
        if same_password(code, account["reset"]):
            return save_password(account, form.password, confirmed=True)
        accounts.change(form.email, {"reset_wrong": account["reset_wrong"] + 1})
    raise Problem("This code is wrong or too old. Check the email, or ask for a new code.")


def back(token):
    """The account of a browser that is still signed in, or None."""
    accounts = store.make_accounts()
    session = accounts.session(token_hash(token))
    if session is None or session["until"] < now():
        return None
    return accounts.by_email(session["email"])


def sign_out(token):
    store.make_accounts().end_session(token_hash(token))


def delete(account):
    """The account and all that was written with it: who is signed in, the Club, and the goals of a player
    who exists only here. Goals and results of a recorded player are about the games data, so they stay."""
    store.make_accounts().delete(account["email"])
    store.make_club().remove(account["player"])
    if account["player"] not in names.NAMES:
        goals = store.make_store()
        for goal in goals.all_goals():
            if goal["player"] == account["player"]:
                goals.delete_goal(goal["id"])


# ---------------------------------------------------------------- which player the account is

def free_players(players):
    """The players of the games data that no account has yet."""
    taken = store.make_accounts().players()
    return [player for player in players if player not in taken]


def play_as(account, player):
    """The person says which player of the games data they are, or goes back to their own name.
    Each player belongs to one account only: that is what keeps others from writing in their name."""
    player = names.code(player)  # their own name may be the one of a recorded player
    if player != account["name"] and player not in names.NAMES:
        raise Problem("Choose a player from the list.")
    if not store.make_accounts().change(account["email"], {"player": player}):
        raise Problem(f"Another account is already {names.name(player)}.")
    if player != account["player"]:  # their card, games and messages in the Club go with them
        store.make_club().rename(account["player"], player)
    return {**account, "player": player}
