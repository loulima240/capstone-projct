"""
About: what PadelBuddy is for, how to start, who made it and who helps. The drawing is in web/about.js.
It reads no games, so it opens even without the data.
"""
from web import draw

# who helps the project, as {"name": ..., "text": ...}: the page shows this part only when there is somebody
PARTNERS = []

draw.full_window()
draw.draw("about", {"partners": PARTNERS}, key="about")
