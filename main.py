"""News Image 20261203 v2 — one-image world-news poster.

Reads STORIES.md next to this file and renders entry.png (1024 by 1024)
into MAKEFUN_OUTPUT_DIR (default /output). All layout numbers come from
the STORIES.md Layout section; all story numbers come from the data file.
"""

# Edition date: 03 December 2026 — the masthead draws "3 December 2026".

import os
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W = 1024
MARGIN = 24
GUTTER = 12
MASTHEAD_H = 64
TICKER_H = 28
MAP_H = 120
HERO_H = 300
ALSO_H = 48
FOOTER_H = 28
COLS = 3
ROWS = 4
HEADLINE = 36
DECK = 26
BODY = 20

REGION_COLORS = {
    "Europe": "navy",
    "Mideast": "darkred",
    "Asia-Pacific": "steelblue",
    "Africa": "darkgreen",
    "N. America": "darkslategray",
    "LatAm": "orange",
    "Oceania": "teal",
}

REGION_CONTINENT = {
    "Europe": "Europe",
    "Mideast": "Asia",
    "Asia-Pacific": "Asia",
    "Africa": "Africa",
    "N. America": "North America",
    "LatAm": "South America",
    "Oceania": "Oceania",
}

FONT_PATHS_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]


def load_font(bold, size):
    paths = FONT_PATHS_BOLD if bold else FONT_PATHS
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def parse_stories(path):
    text = Path(path).read_text()
    stories = []
    left_out = []
    claims = None
    in_left_out = False
    current = None
    for line in text.splitlines():
        m = re.search(r"(\d+) stories, (\d+) regions, (\d+) continents", line)
        if m:
            claims = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if line.startswith("## Left out"):
            in_left_out = True
            continue
        if in_left_out:
            if line.startswith("- "):
                left_out.append(line[2:])
            continue
        if line.startswith("### "):
            body = line[4:]
            num, rest = body.split(". ", 1)
            parts = rest.split(" — ")
            source_date = parts[3]
            source, date = source_date.rsplit(", ", 1)
            current = {
                "n": int(num),
                "title": parts[0],
                "region": parts[1],
                "status": parts[2],
                "source": source,
                "date": date,
                "poster": None,
                "pin": None,
                "deck": None,
            }
            stories.append(current)
            continue
        if current is not None and line.startswith("Poster: "):
            current["poster"] = line[len("Poster: "):]
            pm = re.search(r"pin (-?[\d.]+), (-?[\d.]+)", line)
            if pm:
                current["pin"] = (float(pm.group(1)), float(pm.group(2)))
            continue
        if current is not None and line.startswith("Deck: "):
            current["deck"] = line[len("Deck: "):]
    return stories, left_out, claims


def wrap_text(draw, text, font, max_w):
    words = text.split()
    lines = []
    line = ""
    for word in words:
        trial = word if not line else line + " " + word
        if draw.textlength(trial, font=font) <= max_w:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def truncate(draw, text, font, max_w):
    if draw.textlength(text, font=font) <= max_w:
        return text
    while text and draw.textlength(text, font=font) > max_w:
        text = text[:-1]
    cut = text.rfind(" ")
    if cut > 0:
        text = text[:cut]
    while text and draw.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text + "…"


def cap_lines(draw, lines, font, max_w, max_lines):
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    while lines[-1] and draw.textlength(lines[-1] + "…", font=font) > max_w:
        lines[-1] = lines[-1][:-1]
    lines[-1] = lines[-1] + "…"
    return lines


def draw_pill(draw, x, y, text, font, fill):
    w = int(draw.textlength(text, font=font)) + GUTTER * 2
    draw.rectangle([x, y, x + w, y + TICKER_H], fill=fill)
    draw.text((x + GUTTER, y + (TICKER_H - BODY) // 2), text, font=font, fill="white")
    return w


def main():
    here = Path(__file__).resolve().parent
    stories, left_out, claims = parse_stories(here / "STORIES.md")
    regions = sorted({s["region"] for s in stories})
    pictured = [s for s in stories if s["poster"]]
    continents = sorted({REGION_CONTINENT[s["region"]] for s in stories})
    if claims is None:
        raise ValueError("header claims not found in STORIES.md")
    if len(stories) != claims[0] or len(regions) != claims[1]:
        raise ValueError("header claims do not match parsed stories")
    if len(continents) != claims[2]:
        raise ValueError("header continent claim does not match parsed stories")
    if len(pictured) < COLS * ROWS:
        raise ValueError("not enough pictured stories for the grid")
    for s in pictured:
        if s["pin"] is None:
            raise ValueError("pictured story without map pin")

    img = Image.new("RGB", (W, W), "white")
    draw = ImageDraw.Draw(img)
    font_head = load_font(True, HEADLINE)
    font_deck = load_font(False, DECK)
    font_body = load_font(False, BODY)
    font_body_bold = load_font(True, BODY)

    edition_date = stories[0]["date"]

    # Masthead
    draw.rectangle([0, 0, W, MASTHEAD_H], fill="navy")
    draw.text(
        (MARGIN, (MASTHEAD_H - HEADLINE) // 2),
        "THE WORLD TODAY",
        font=font_head,
        fill="white",
    )
    date_w = draw.textlength(edition_date, font=font_deck)
    draw.text(
        (W - MARGIN - date_w, (MASTHEAD_H - DECK) // 2),
        edition_date,
        font=font_deck,
        fill="gold",
    )

    # Ticker
    tick_y = MASTHEAD_H
    draw.rectangle([0, tick_y, W, tick_y + TICKER_H], fill="darkred")
    tick_text = " • ".join(s["title"] for s in stories[:3]).upper()
    tick_text = truncate(draw, tick_text, font_body_bold, W - MARGIN * 2)
    draw.text(
        (MARGIN, tick_y + (TICKER_H - BODY) // 2),
        tick_text,
        font=font_body_bold,
        fill="white",
    )

    # Map band
    map_y = MASTHEAD_H + TICKER_H
    map_x = MARGIN
    map_w = W - MARGIN * 2
    draw.rectangle([map_x, map_y, map_x + map_w, map_y + MAP_H], fill="lightsteelblue")
    draw.text(
        (map_x + GUTTER, map_y + GUTTER),
        "WHERE IT HAPPENED",
        font=font_body_bold,
        fill="navy",
    )
    for i in range(5):
        lon = -180 + i * 90
        gx = map_x + (lon + 180) * map_w / 360
        draw.line([(gx, map_y), (gx, map_y + MAP_H)], fill="white", width=1)
        lat = -60 + i * 30
        gy = map_y + (90 - lat) * MAP_H / 180
        draw.line([(map_x, gy), (map_x + map_w, gy)], fill="white", width=1)
    placed = []
    for s in pictured:
        lon, lat = s["pin"]
        px = map_x + (lon + 180) * map_w / 360
        py = map_y + (90 - lat) * MAP_H / 180
        px = max(map_x + TICKER_H // 2, min(px, map_x + map_w - TICKER_H // 2))
        py = max(map_y + TICKER_H // 2, min(py, map_y + MAP_H - TICKER_H // 2))
        while any(
            abs(px - qx) < TICKER_H and abs(py - qy) < TICKER_H for qx, qy in placed
        ):
            px = px + TICKER_H
            if px > map_x + map_w - TICKER_H // 2:
                px = map_x + TICKER_H // 2
                py = py + TICKER_H
        placed.append((px, py))
        draw.rectangle(
            [
                px - TICKER_H // 2,
                py - TICKER_H // 2,
                px + TICKER_H // 2,
                py + TICKER_H // 2,
            ],
            fill="red",
        )
        num = str(s["n"])
        nw = draw.textlength(num, font=font_body_bold)
        draw.text((px - nw // 2, py - BODY // 2), num, font=font_body_bold, fill="white")

    # Hero
    hero = pictured[0]
    hero_y = map_y + MAP_H
    hero_x = MARGIN
    hero_w = W - MARGIN * 2
    ill_w = hero_w * 2 // 3
    draw.rectangle([hero_x, hero_y, hero_x + ill_w, hero_y + HERO_H], fill="lightblue")
    sun_cx = hero_x + ill_w // 2
    sun_cy = hero_y + MASTHEAD_H
    draw.ellipse(
        [sun_cx - MARGIN, sun_cy - MARGIN, sun_cx + MARGIN, sun_cy + MARGIN],
        fill="gold",
    )
    bwidth = ill_w // 3
    heights = [HERO_H * 2 // 3, HERO_H // 2, HERO_H * 3 // 4]
    bcolors = ["navy", "dimgray", "darkslategray"]
    for i in range(3):
        bx = hero_x + i * bwidth
        bh = heights[i]
        draw.rectangle(
            [bx, hero_y + HERO_H - bh, bx + bwidth - GUTTER, hero_y + HERO_H],
            fill=bcolors[i],
        )
    draw.ellipse(
        [hero_x + bwidth // 2 - MARGIN, hero_y + HEADLINE, hero_x + bwidth // 2 + MARGIN, hero_y + HEADLINE + MARGIN * 2],
        fill="gray",
    )
    draw.rectangle(
        [hero_x, hero_y + HERO_H - MARGIN, hero_x + ill_w, hero_y + HERO_H],
        fill="darkslategray",
    )
    tag = "TOP STORY"
    tag_w = int(draw.textlength(tag, font=font_body_bold)) + GUTTER * 2
    draw.rectangle([hero_x, hero_y, hero_x + tag_w, hero_y + TICKER_H], fill="red")
    draw.text(
        (hero_x + GUTTER, hero_y + (TICKER_H - BODY) // 2),
        tag,
        font=font_body_bold,
        fill="white",
    )
    tx = hero_x + ill_w + GUTTER
    tw = hero_w - ill_w - GUTTER
    ty = hero_y + GUTTER
    pill_fill = "green" if hero["status"] == "TODAY" else "darkorange"
    draw_pill(draw, tx, ty, hero["status"], font_body_bold, pill_fill)
    ty = ty + TICKER_H + GUTTER
    hlines = cap_lines(
        draw, wrap_text(draw, hero["title"], font_head, tw), font_head, tw, 3
    )
    for line in hlines:
        draw.text((tx, ty), line, font=font_head, fill="black")
        ty = ty + HEADLINE
    ty = ty + GUTTER
    if hero["deck"]:
        dlines = cap_lines(
            draw, wrap_text(draw, hero["deck"], font_deck, tw), font_deck, tw, 3
        )
        for line in dlines:
            draw.text((tx, ty), line, font=font_deck, fill="black")
            ty = ty + DECK
    draw.text(
        (tx, hero_y + HERO_H - BODY - GUTTER),
        hero["source"] + " — " + hero["date"],
        font=font_body,
        fill="dimgray",
    )

    # Grid: 12 pictured stories after the hero
    also_y = W - FOOTER_H - ALSO_H
    grid_y = hero_y + HERO_H
    grid_bottom = also_y - GUTTER
    col_w = (W - MARGIN * 2 - (COLS - 1) * GUTTER) // COLS
    row_h = (grid_bottom - grid_y - (ROWS - 1) * GUTTER) // ROWS
    grid_stories = pictured[1:]
    for idx, s in enumerate(grid_stories):
        col = idx % COLS
        row = idx // COLS
        x = MARGIN + col * (col_w + GUTTER)
        y = grid_y + row * (row_h + GUTTER)
        draw.rectangle([x, y, x + col_w, y + row_h], outline="lightgray", width=1)
        draw.rectangle([x, y, x + col_w, y + GUTTER], fill=REGION_COLORS[s["region"]])
        draw.rectangle(
            [x, y + GUTTER, x + TICKER_H, y + GUTTER + TICKER_H], fill="red"
        )
        num = str(s["n"])
        nw = draw.textlength(num, font=font_body_bold)
        draw.text(
            (x + (TICKER_H - nw) // 2, y + GUTTER + (TICKER_H - BODY) // 2),
            num,
            font=font_body_bold,
            fill="white",
        )
        head_x = x + TICKER_H + GUTTER
        head_w = col_w - TICKER_H - GUTTER * 2
        hlines = cap_lines(
            draw,
            wrap_text(draw, s["title"], font_body_bold, head_w),
            font_body_bold,
            head_w,
            2,
        )
        hy = y + GUTTER
        for line in hlines:
            draw.text((head_x, hy), line, font=font_body_bold, fill="black")
            hy = hy + BODY
        draw.text(
            (x + GUTTER, y + row_h - BODY - GUTTER),
            s["source"],
            font=font_body,
            fill="dimgray",
        )

    # Also-on strip: every story not pictured
    also_items = [s for s in stories if not s["poster"]]
    also_text = "ALSO ON: " + " • ".join(s["title"] for s in also_items)
    alines = wrap_text(draw, also_text, font_body, W - MARGIN * 2)
    for li, line in enumerate(alines[:2]):
        draw.text((MARGIN, also_y + li * BODY), line, font=font_body, fill="black")

    # Footer: left-out items only, topic + date
    foot_y = W - FOOTER_H
    draw.rectangle([0, foot_y, W, W], fill="black")
    foot_text = "LEFT OUT — NOT IN TODAY'S POSTER: " + " • ".join(left_out)
    foot_text = truncate(draw, foot_text, font_body_bold, W - MARGIN * 2)
    draw.text(
        (MARGIN, foot_y + (FOOTER_H - BODY) // 2),
        foot_text,
        font=font_body_bold,
        fill="white",
    )

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    img.save(out_dir / "entry.png")


if __name__ == "__main__":
    main()
