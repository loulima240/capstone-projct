"""
The player's report, one A4 page in PDF that can be downloaded from the Players page.

We wanted a player to be able to take something home. We used AI to write this file, mostly for the design of
the page, which is a long list of positions and sizes. We read it, and we can explain how it works and where
each number comes from.

It doesn't calculate any number. They all come from player_page.page_data(), and the shots to practise come
from player_summary.strong_and_weak(), so the report says the same as the page, the chart and the coach.
The report itself is not written by AI. The sentences are below, and we put the player's numbers in them.
"""
import sys
from datetime import date
from functools import cache

from fpdf import FPDF

from padelbuddy import config, names, player_page, player_summary

FONTS = config.ROOT / "web" / "fonts"  # Archivo, the font of the site
LOGO = config.ROOT / "web" / "logo.png"  # the same drawing is in web/style.css, for the menu
NAVY, BLUE, BALL = (7, 20, 46), (20, 86, 196), (220, 255, 60)  # the colours of web/style.css
WHITE, GREY, PALE = (255, 255, 255), (84, 98, 128), (230, 237, 251)
LEFT, MIDDLE = 15, 109  # in millimetres, the left margin and where the second column starts
COLUMN = 86  # the width of each of the two columns


# ---------------------------------------------------------------- what it says

def nice(shot_type):
    return shot_type.replace("_", " ")


def together(players):
    return " and ".join(names.name(player) for player in players)


def month(text):
    """'2026-03' -> 'March 2026'"""
    return f"{date.fromisoformat(text + '-01'):%B %Y}"


def about(page):
    """Says what the report is based on."""
    first, last = page["months"][0]["month"], page["months"][-1]["month"]
    when = f"in {month(first)}" if first == last else f"from {month(first)} to {month(last)}"
    shots = sum(s["shots"] for s in page["shots"])
    games = page["overall"]["games"]
    return (f"Plays mostly on the {page['side']}. Based on {games} {'match' if games == 1 else 'matches'} "
            f"and {shots:,} shots, {when}.")


def sure(shot):
    """Returns a warning if the shot was played few times, like the coach does."""
    return " Still early, with few shots." if shot["shots"] < player_summary.MIN_PLAN_SHOTS else ""


def strong_text(shot):
    return (f"{shot['error_pct']:.1f}% of {shot['shots']:,} shots were errors. "
            f"The average of all players is {shot['all_players_error_pct']:.1f}%.{sure(shot)}")


def practise_text(shot):
    text = f"{shot['error_pct']:.1f}% of {shot['shots']:,} shots were errors. "
    average = shot["all_players_error_pct"]
    if shot["error_vs_average"] > 1:
        text += f"The goal: get down to the average of all players, {average:.1f}%."
    else:  # for a strong player, when every shot is at least as good as the average
        text += f"Already level with the average of all players, {average:.1f}%, or better."
    return text + sure(shot)


def season_text(change):
    """Says how the second half of the season compares with the first."""
    if change is None:
        return "The comparison starts with the second month of matches."
    text = f"Points won went from {change['points_before']:.1f}% in the first half to " \
           f"{change['points_after']:.1f}% in the second."
    for words, shot in (("Fewer", change["better"]), ("More", change["worse"])):
        if shot:
            text += f" {words} errors on the {nice(shot['shot_type'])}: " \
                    f"{shot['before']:.1f}% to {shot['after']:.1f}%."
    return text


def partner_text(best, min_games):
    if best is None:
        return f"The place is open. A partner counts from {min_games} matches together."
    return (f"{names.name(best['partner'])}. Together they won {best['won_points_pct']:.1f}% of the points "
            f"and {best['won_games']} of {best['games']} matches.")


# ---------------------------------------------------------------- how it looks

def write(pdf, x, y, text, size=9.5, font="regular", color=NAVY, width=0, align="L"):
    """Writes text with its top left corner at x, y. If it has a width, the text breaks into lines."""
    pdf.set_font(font, size=size)
    pdf.set_text_color(color)
    pdf.set_xy(x, y)
    pdf.multi_cell(width, size * 0.47, text, align=align)


def box(pdf, x, y, width, height, color):
    pdf.set_fill_color(color)
    pdf.rect(x, y, width, height, style="F")


def draw_top(pdf, page):
    box(pdf, 0, 0, 210, 58, BLUE)
    box(pdf, 0, 58, 210, 24, NAVY)
    pdf.image(LOGO, LEFT, 11.4, 6)
    write(pdf, LEFT + 8, 12.3, "PadelBuddy", 11, "wide", WHITE)
    write(pdf, 145, 12.5, "Player report", 10, "bold", WHITE, width=50, align="R")
    write(pdf, LEFT - 1, 25, names.name(page["name"]), 38, "wide", WHITE)
    write(pdf, LEFT, 45, about(page), 10, "regular", WHITE, width=180)

    overall, rank = page["overall"], page["rank"]
    numbers = [(f"{overall['won_points_pct']:.1f}%", "points won"),
               (str(overall["won_games"]), f"of {overall['games']} matches won")]
    if rank:
        numbers.append((f"#{rank['place']}", f"of {rank['of']} players by points won"))
    if page["ball_kmh"]:
        numbers.append((str(page["ball_kmh"]), "km/h average ball speed"))
    numbers.append((str(round(page["metres_per_minute"])), "metres run per minute"))
    for i, (number, label) in enumerate(numbers):
        write(pdf, LEFT + i * 37, 63.5, number, 17, "wide", BALL if i == 0 else WHITE)
        write(pdf, LEFT + i * 37, 72.5, label, 8, "regular", WHITE)


def draw_games(pdf, games, y):
    won = sum(game["won"] for game in games)
    title = "Last match" if len(games) == 1 else f"Last {len(games)} matches"
    write(pdf, LEFT, y, f"{title}: {won} won, {len(games) - won} lost", 13, "wide")
    for i, game in enumerate(games):
        row = y + 9 + i * 6.5
        if game["won"]:
            box(pdf, LEFT, row, 11, 5, BALL)
        write(pdf, LEFT, row + 0.4, "Won" if game["won"] else "Lost", 8.5, "bold", width=11, align="C")
        write(pdf, 29, row + 0.3, f"{date.fromisoformat(game['date']):%d %b %Y}", 9, color=GREY)
        write(pdf, 51, row + 0.3, game["score"].replace(" ", "  "), 9, "bold")
        players = f"against {together(game['opponents'])}"
        if game["partners"]:
            players = f"with {together(game['partners'])} {players}"
        write(pdf, 77, row + 0.3, players, 9)


def draw_points(pdf, x, y, title, shots, explain, empty):
    """Draws one column, with the strong points or with what to practise."""
    write(pdf, x, y, title, 13, "wide")
    if not shots:
        write(pdf, x, y + 9, empty, color=GREY, width=COLUMN)
    for i, shot in enumerate(shots):
        write(pdf, x, y + 9 + i * 18, nice(shot["shot_type"]).capitalize(), 10.5, "bold")
        write(pdf, x, y + 14 + i * 18, explain(shot), 9, color=GREY, width=COLUMN)


def draw_shots(pdf, shots, weakest, y):
    """Draws one bar per shot type, with the share that were errors next to the average of all players."""
    write(pdf, LEFT, y, "Errors on each shot", 13, "wide")
    write(pdf, LEFT, y + 7, "The upright line is the average of all players.", 8.5, color=GREY)
    longest = max([1] + [max(s["error_pct"], s["all_players_error_pct"]) for s in shots])
    start, length = 46, 40
    step = min(5.7, 52 / max(1, len(shots)))  # with more shot types, the rows are closer together
    for i, shot in enumerate(shots):
        row = y + 14 + i * step
        write(pdf, LEFT, row, nice(shot["shot_type"]).capitalize(), 9)
        if not shot["all_players_error_pct"]:
            write(pdf, start, row, "No errors recorded for any player", 8.5, color=GREY)
            continue
        box(pdf, start, row + 0.3, length, 3.6, PALE)
        color = BALL if shot["shot_type"] == weakest else BLUE
        box(pdf, start, row + 0.3, shot["error_pct"] / longest * length, 3.6, color)
        box(pdf, start + shot["all_players_error_pct"] / longest * length - 0.3, row - 0.3, 0.6, 4.8, NAVY)
        write(pdf, start + length + 1, row, f"{shot['error_pct']:.1f}%", 9, "bold", width=14)


def draw_court(pdf, court, shot_type, y):
    """Draws the player's half of the court, with the net at the top and the share of the shots in each
    zone."""
    zones = court.get(shot_type, court["all"])["zones"]
    total = sum(zones) or 1
    title = f"{nice(shot_type)}: where it's hit" if shot_type in court else "Where the shots are hit"
    x, size = MIDDLE, 51
    write(pdf, x, y, title.capitalize(), 13, "wide")
    write(pdf, x, y + 7, "The net is at the top.", 8.5, color=GREY)
    top = y + 14
    box(pdf, x, top, size, size, BLUE)
    pdf.set_draw_color(WHITE)
    pdf.set_line_width(0.5)
    service = top + size * 0.695  # the service line is 6.95 metres from the net
    pdf.line(x, service, x + size, service)
    pdf.line(x + size / 2, top, x + size / 2, service)
    most = max(zones)
    for i, count in enumerate(zones):
        height = [0.25, 0.55, 0.85][i // 3]  # the middle of the net, in between and back zones
        if i in (1, 4):  # the line in the middle of the court stops before and after the number
            box(pdf, x + size / 2 - 1, top + size * height - 4, 2, 8, BLUE)
        chosen = count == most and count > 0
        write(pdf, x + (i % 3) * size / 3, top + size * height - 2.5, f"{count / total * 100:.0f}%",
              14 if chosen else 10, "wide", BALL if chosen else WHITE, width=size / 3, align="C")


@cache  # only calculated once per player, like page_data
def make(player):
    """Returns the PDF, in bytes."""
    page = player_page.page_data(player)
    strong, weak = player_summary.strong_and_weak(page["shots"])
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_margin(0)
    pdf.c_margin = 0  # no space around the text, so it starts exactly at x
    for font, file in {"regular": "Regular", "bold": "Bold", "wide": "Wide"}.items():
        pdf.add_font(font, fname=FONTS / f"Archivo-{file}.ttf")
    pdf.set_title(f"PadelBuddy: {names.name(player)}")
    pdf.set_lang("en")
    pdf.add_page()

    draw_top(pdf, page)
    draw_games(pdf, page["last_games"], y=90)
    draw_points(pdf, LEFT, 138, "Strong points", strong, strong_text,
                "Every shot has room to grow. A shot with fewer errors than the average goes here.")
    draw_points(pdf, MIDDLE, 138, "What to practise", weak, practise_text,
                "More shots will show what to practise.")
    draw_shots(pdf, page["shots"], page["weak"], y=185)
    draw_court(pdf, page["court"], page["weak"], y=185)
    write(pdf, LEFT, 256, "This season", 10.5, "bold")
    write(pdf, LEFT, 261, season_text(page["change"]), 9, color=GREY, width=COLUMN)
    write(pdf, MIDDLE, 256, "Best partner", 10.5, "bold")
    partner = partner_text(page["best_partner"], page["min_games"])
    write(pdf, MIDDLE, 261, partner, 9, color=GREY, width=COLUMN)
    write(pdf, LEFT, 284, "Every number is counted from the player's matches. A shot is judged only "
          f"with at least {player_summary.MIN_SHOTS} played.", 8, color=GREY)
    return bytes(pdf.output())


if __name__ == "__main__":
    # To test it:  uv run python -m padelbuddy.report P52   (writes P52.pdf in the data/ folder)
    path = config.DATA_DIR / f"{sys.argv[1]}.pdf"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(make(sys.argv[1]))
    print(path)
