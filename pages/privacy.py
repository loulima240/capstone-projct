"""
Privacy: what the app keeps about a person, why, who else handles it and how to have it deleted, as the GDPR
asks (Article 13). The drawing is in web/privacy.js. If the app starts to keep or send something else, the
text there has to change too.
"""
from web import draw

CONTACT = ""  # the email for questions about personal data: the page needs one before it is public
UNTIL = "31 July 2027"  # when everything that people wrote is deleted, at the latest

draw.full_window()
draw.draw("privacy", {"contact": CONTACT, "until": UNTIL}, key="privacy")
