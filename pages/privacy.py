"""
Privacy page, with what the app saves about a person, why, who else has access to it and how to ask us to
delete it, as the GDPR asks (Article 13). web/privacy.js draws it. If the app starts to save or send
something new, we have to change the text there too.
"""
from web import draw

CONTACT = "20241710@novaims.unl.pt"  # for questions about personal data
UNTIL = "31 July 2027"  # when everything that people wrote is deleted, at the latest

draw.full_window()
draw.draw("privacy", {"contact": CONTACT, "until": UNTIL}, key="privacy")
