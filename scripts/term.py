"""Shared drawing helpers for the terminal SVGs. The layout switches with use_phone()."""
import base64
import re
from html import escape
from io import BytesIO
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/term"

# Desktop layout. Phones get their own files, set by use_phone().
W, PAD, PHONE = 840, 28, False
BG, INK, SOFT, RULE, ORANGE, STRIP = "#0c0a09", "#fafaf9", "#a6a09b", "#79716b", "#ff6900", "#1c1917"
TONES = [RULE, SOFT, INK, ORANGE]
ADVANCE = 0.62  # Width of every character, in ems.

ICONS = {
    "job": "M5 1h6v3h4v10H1V4h4zm2 2v1h2V3zM3 6v2h4V7h2v1h4V6zm0 3v3h10V9H9v1H7V9z",
    "pin": "M5 1h6v1h2v2h1v6h-2v2h-2v2H9v1H7v-1H6v-2H4v-2H2V4h1V2h2zm0 3v5h1v2h1v1h2v-1h1V9h1V4zm2 1h2v3H7z",
    "arrow": "M4 1h3v2h2v2h2v2h2v2h-2v2H9v2H7v2H4v-2h2v-2h2V9h2V7H8V5H6V3H4z",
    "link": "M5 2h9v9h-2V6h-2v2H8v2H6v2H4v2H2v-2h1v-2h2V8h2V6h2V4H5z",
}


def use_phone():
    global W, PAD, PHONE
    W, PAD, PHONE = 420, 20, True


def font_face(family, file, chars):
    font = TTFont(ROOT / "scripts/fonts" / file, recalcTimestamp=False)
    chars &= {chr(c) for c in font.getBestCmap()}
    if not chars - {" "}:
        return ""
    options = Options(flavor="woff2", layout_features=[], hinting=False, notdef_outline=False)
    subsetter = Subsetter(options)
    subsetter.populate(text="".join(chars))
    subsetter.subset(font)
    font.flavor = "woff2"
    data = BytesIO()
    font.save(data)
    src = base64.b64encode(data.getvalue()).decode()
    return f"@font-face{{font-family:{family};src:url(data:font/woff2;base64,{src});font-weight:200 800}}"


def text(x, y, value, size=15, fill=INK, weight=450, extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{fill}" font-weight="{weight}"{extra}>{escape(value, False)}</text>'


def display(x, y, value, size, fill=INK, spacing=-0.045, weight=700):
    return text(x, y, value, size, fill, weight, f' class="d" letter-spacing="{size * spacing:.2f}"')


def end(right, value, size):
    return right - len(value) * size * ADVANCE


def icon(name, x, y, size, fill=INK):
    return f'<path transform="translate({x:g} {y:g}) scale({size / 16:g})" fill="{fill}" fill-rule="evenodd" d="{ICONS[name]}"/>'


def rule(y):
    return f'<path d="M{PAD} {y}H{W - PAD}" stroke="{RULE}" stroke-dasharray="4 3"/>'


def prompt(y, path="~"):
    who = text(PAD, y, "kenny@reyes", 16, INK, 700)
    x = PAD + 12 * 16 * ADVANCE
    where = text(x, y, path, 16, SOFT)
    x += (len(path) + 1) * 16 * ADVANCE
    return who + where + icon("arrow", x - 3, y - 13, 16) + f'<rect class="cursor" x="{x + 19:g}" y="{y - 14}" width="16" height="16" fill="{ORANGE}"/>'


def save(name, height, body, css="", width=None, bg=BG):
    width = width or W
    name += "-phone" if PHONE else ""
    chars = set("".join(re.findall(r">([^<]+)</text>", body))) | {"&"}
    krypton = set("".join(re.findall(r'class="d"[^>]*>([^<]+)<', body)))
    style = (font_face("Neon", "neon.woff2", set(chars)) + font_face("Symbols", "symbols.woff2", set(chars))
             + (font_face("Krypton", "krypton.woff2", krypton) if krypton else "")
             + "text{font-family:Neon,Symbols,ui-monospace,monospace;white-space:pre;font-variant-ligatures:none}"
             ".d{font-family:Krypton,Symbols,ui-monospace,monospace}"
             "@keyframes blink{50%{opacity:0}}.cursor{animation:blink 1.1s steps(1) infinite}"
             + css + "@media(prefers-reduced-motion:reduce){*{animation:none!important}.intro-only{display:none}}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}" preserveAspectRatio="none" style="background:{bg}">'
           f'<style>{style}</style><rect width="100%" height="100%" fill="{bg}"/>{body}</svg>\n')
    (OUT / f"{name}.svg").write_text(svg)


def heading(title, command, y=52):
    return display(PAD, y, title, 34, ORANGE, -0.065) + text(end(W - PAD, "$ " + command, 14), y - 2, "$ " + command, 14, SOFT) + rule(y + 20)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("é", "e")).strip("-")
