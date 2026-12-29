"""
The only emails the app sends: the code to choose a new password. They leave from the Gmail account of the
project (EMAIL_ADDRESS), with an app password made for this (EMAIL_PASSWORD), not the one of the account.
Without these two settings nothing is sent, and the pages do not offer it.
"""
import smtplib
import ssl
import sys
from email.message import EmailMessage

from padelbuddy import config


def ready():
    return bool(config.EMAIL_ADDRESS and config.EMAIL_PASSWORD)


def send(to, subject, text):
    """Raises OSError when the email could not leave: no connection, or Gmail refused it."""
    message = EmailMessage()
    message["From"], message["To"] = f"{config.APP_NAME} <{config.EMAIL_ADDRESS}>", to
    message["Subject"] = subject
    message.set_content(text)
    safe = ssl.create_default_context()  # it checks that who answers is really Gmail
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10, context=safe) as server:
        server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
        server.send_message(message)


if __name__ == "__main__":
    # Try it by hand:  uv run python -m padelbuddy.mail somebody@example.com
    send(sys.argv[1], "PadelBuddy: a test", "If you can read this, the app can send emails.")
    print("Sent.")
