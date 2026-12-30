"""
Terms page, with what a person accepts when they create an account. web/terms.js draws it. If the text there
changes, TERMS in accounts.py has to change too, and then everybody who has an account is asked again.
"""
from padelbuddy import accounts, config
from web import draw

draw.full_window()
draw.draw("terms", {"version": accounts.TERMS, "contact": config.CONTACT, "until": config.UNTIL}, key="terms")
