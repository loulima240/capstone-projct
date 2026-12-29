"""
Privacy: what the app keeps about a person, why, who else handles it and how to have it deleted, as the GDPR
asks (Article 13). The drawing is in web/privacy.js. If the app starts to keep or send something else, the
text there has to change too.
"""
from padelbuddy import mail
from web import draw

CONTACT = "20241710@novaims.unl.pt"  # for questions about personal data
UNTIL = "31 July 2027"  # when everything that people wrote is deleted, at the latest

draw.full_window()
draw.draw("privacy", {"contact": CONTACT, "until": UNTIL, "emails": mail.ready()}, key="privacy")
