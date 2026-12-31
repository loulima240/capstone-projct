"""
About page, with what PadelBuddy is for, how to start, who made it and who helps. web/about.js draws it.
It doesn't read the games, so it opens even without the data.
"""
import base64
from functools import cache

from web import draw

# The two partners of the project, each with a name, a logo (a .png or .webp in web/about/) and a site. The
# band in web/style.css is drawn for two. The first logo keeps its colours and the second one is shown in
# white. `symbol` is for a logo without the name, which we write next to it.
PARTNERS = [{"name": "MatchlyticsAI", "logo": "matchlytics.webp", "site": "https://matchlytics.ai"},
            {"name": "TiePlayer", "logo": "tieplayer.webp", "site": "https://www.tiesports.com/tieplayer",
             "symbol": True}]
# One phone for each question of the page, in the same order as in web/about.js.
PHONES = {"player": "A player in PadelBuddy: where their shots were hit, on the court",
          "season": "A season in PadelBuddy: the points won in each month, and the shots that changed",
          "match": "A match in PadelBuddy: the two pairs, and a rally played again on the court"}


@cache  # the files don't change while the app runs
def picture(name):
    """Returns a picture of web/about/ as an address that the page can show."""
    path = draw.WEB / "about" / name
    return f"data:image/{path.suffix[1:]};base64,{base64.b64encode(path.read_bytes()).decode()}"


phones = [{"url": picture(f"{name}.webp"), "shows": text} for name, text in PHONES.items()]
partners = [{**partner, "logo": picture(partner["logo"])} for partner in PARTNERS]
draw.full_window()
draw.draw("about", {"phones": phones, "partners": partners}, key="about")
