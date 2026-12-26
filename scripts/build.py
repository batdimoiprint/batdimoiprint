# /// script
# dependencies = ["fonttools", "brotli"]
# ///
"""Builds README.md and the SVGs in assets/term from the terminal portfolio.

Run: uv run scripts/build.py [path to kenny-terminal]

GitHub shows SVGs as images: no scripts, no outside fonts, no links inside. So
fonts are subset and embedded, motion is CSS, and each link is its own slice.
"""
import json
import subprocess
import sys
from html import escape
from pathlib import Path

import term
from term import ADVANCE, BG, INK, ORANGE, OUT, ROOT, RULE, SOFT, STRIP, TONES, display, end, heading, icon, prompt, rule, save, slug, text

PORTFOLIO = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "portfoliomaxxing/kenny-terminal").resolve()

GITHUB = "https://github.com/batdimoiprint"
LINKS = [
    ("~", "portfolio", "https://kennyreyes.dev"),
    ("1", "linkedin", "https://linkedin.com/in/john-kenny-reyes"),
    ("2", "email", "mailto:johnkennyreyes21@gmail.com"),
    ("3", "résumé", "https://kennyreyes.dev/resume.pdf"),
]
JOBS = [
    ("Eden Ventures", "Software Engineer Intern", "Sep 2026 – Present",
     ["I build interfaces, integrate APIs", "and fix bugs."]),
    ("Microsoft Student Community QCU", "Cloud Infrastructure Head", "Jun 2026 – Present",
     ["Launched the student portal on Azure:", "20,000 requests in the first 3 hours."]),
    ("Quezon City University", "BS in Information Technology", "Expected Jul 2027", []),
]
CERTS = [
    ("GitHub Foundations", "GitHub"),
    ("Google AI Professional Certificate", "Google"),
    ("Microsoft Azure Fundamentals", "DataCamp"),
    ("Introduction to Cloud 101", "AWS Educate"),
    ("AWS Technical Essentials", "AWS Educate"),
]
# Public proof, in the order of CERTS. The last certificate has no public page.
PROOF = [
    ("✓", "github", "https://learn.microsoft.com/en-us/users/johnkennyreyes/credentials/2137385954e901b0"),
    ("✓", "google", "https://www.coursera.org/account/accomplishments/specialization/19BS5LQAH3S6"),
    ("✓", "azure", "https://www.datacamp.com/completed/statement-of-accomplishment/track/3ab8cacf6c69ec9833892a038b1af3c01c91ed6e"),
    ("✓", "aws", "https://www.credly.com/badges/82f29036-484c-48ac-a357-c9663eb453f0/public_url"),
]
PROJECTS = [
    ("★", "Schatzies Events", "QR code RSVPs and an organizer dashboard", "https://www.schatziesevents.com"),
    ("★", "Flowboard", "Drag-and-drop task boards for teams", f"{GITHUB}/Flowboard-Project-Management-System"),
    ("★", "ACCS", "Forums, consultations and private reports", "https://access-ccs.com"),
    ("★", "MSC QCU Terraform", "Azure hosting and Cloudflare DNS in code", "https://github.com/microsoft-student-community-qcu/msc-qcu-main-terraform"),
    ("★", "1618 Office Solutions", "Office supply store with sales forecasting", f"{GITHUB}/e-commerce-sales-prediction-frontend"),
    ("·", "Lively Notes", "Offline notes for Wallpaper Engine", f"{GITHUB}/lively-notes-frontend"),
    ("·", "agent-rpc", "Discord Rich Presence for coding agents", f"{GITHUB}/agent-rpc"),
    ("·", "kitcode", "Agent-first IDE for the Kitty terminal", f"{GITHUB}/kitcode"),
]


def film(frames, x, y, size, line, seconds, name, repeat="infinite", weight=600):
    """Stacks the frames and moves them past a window, one step per frame."""
    rows = len(frames[0][0])
    high = round(rows * size * line, 2)
    step = round((rows + 2) * size * line, 2)  # Blank rows keep tall characters out of the next frame.
    width = max(len(row) for frame in frames for layer in frame for row in layer) * size * ADVANCE
    layers = []
    for tone in range(len(frames[0])):
        body = []
        for i, frame in enumerate(frames):
            for n, row in enumerate(frame[tone]):
                if row.strip():
                    skip = len(row) - len(row.lstrip())
                    body.append(f'<text x="{skip * size * ADVANCE:.4g}" y="{i * step + (n + 0.8) * size * line:.6g}">{row.lstrip()}</text>')
        fill = INK if len(frames[0]) == 1 else TONES[tone]
        layers.append(f'<g fill="{fill}">{"".join(body)}</g>')
    css = (f"@keyframes {name}{{to{{transform:translateY({-step * len(frames):g}px)}}}}"
           f".{name}{{animation:{name} {seconds:g}s steps({len(frames)}) {repeat}}}")
    art = (f'<svg x="{x:g}" y="{y:g}" width="{width:.5g}" height="{high:g}" overflow="hidden">'
           f'<g class="{name}" font-size="{size:g}" font-weight="{weight}">{"".join(layers)}</g></svg>')
    return css, art


def header(frames):
    size = 5.9 if term.PHONE else 6.1
    x, y = term.PAD - 11.5 * size * ADVANCE, (24 if term.PHONE else 30) - 10 * size
    drop, intro = film(frames["intro"], x, y, size, 1, 1.2, "drop", "both", 700)
    spin, idle = film(frames["idle"], x, y, size, 1, 14, "spin", weight=700)
    # The idle strip waits, hidden, until every character has landed.
    css = (drop + spin.replace("infinite", "1.2s infinite")
           + "@keyframes gone{to{visibility:hidden}}.intro-only{animation:gone 0s 1.2s both}"
           "@keyframes wait{from{visibility:hidden}}.idle{animation:wait 1.2s steps(1)}")
    left, top = (term.PAD, 368) if term.PHONE else (448, 118)
    body = (f'<g class="intro-only">{intro}</g><g class="idle">{idle}</g>'
            + display(left - 3, top, "Kenny Reyes", 61 if term.PHONE else 59, ORANGE, -0.06, 800)
            + text(left, top + 35, "Software engineer · Cloud & AI", 20, INK, 530, ' letter-spacing="-.6"')
            + icon("job", left, top + 70, 14) + text(left + 24, top + 82, "Software Engineer Intern @ Eden Ventures", 13.6, SOFT)
            + icon("pin", left, top + 97, 14) + text(left + 24, top + 109, "Quezon City, Philippines", 13.6, SOFT))
    base = 508 if term.PHONE else 330
    save("header", base + 62, body + rule(base) + prompt(base + 36), css)


def strip(prefix, links):
    width = term.W / len(links)
    box, size, gap = (15, 12.5, 6) if term.PHONE else (18, 15, 10)
    for key, label, _ in links:
        total = box + gap + len(label) * size * ADVANCE + (0 if term.PHONE else 18)
        x = (width - total) / 2
        body = (f'<rect x="{x:g}" y="{22 - box / 2:g}" width="{box}" height="{box}" fill="{ORANGE}"/>'
                + text(x + (box - (box - 4) * ADVANCE) / 2, 22 + box * 0.28, key, box - 4, BG, 700)
                + text(x + box + gap, 22 + size * 0.36, label, size, INK, 650)
                + ("" if term.PHONE else icon("link", x + total - 11, 17, 11, SOFT)))
        save(f"{prefix}-{slug(label)}", 44, body, width=width, bg=STRIP)


def background():
    """Experience and certifications: side by side, or stacked on a phone."""
    left, width = term.PAD, term.W - 2 * term.PAD if term.PHONE else 364

    def head(x, y, title, command):
        command = "$ " + command
        return (display(x, y, title, 34, ORANGE, -0.065) + text(end(x + width, command, 14), y - 2, command, 14, SOFT)
                + f'<path d="M{x} {y + 20}h{width}" stroke="{RULE}" stroke-dasharray="4 3"/>')

    body, y, dots = head(left, 52, "Experience", "git log --graph"), 112, []
    for title, role, dates, about in JOBS:
        dots.append(y)
        body += display(left + 34, y, title, 18) + text(left + 34, y + 22, role, 14, SOFT) + text(left + 34, y + 42, dates, 14, SOFT)
        for i, line in enumerate(about):
            body += text(left + 34, y + 66 + i * 20, line, 14)
        y += 66 + 20 * len(about) + 18
    body += f'<path d="M{left + 7} {dots[0] - 6}V{dots[-1] - 6}" stroke="{RULE}" stroke-width="1.5"/>'
    body += "".join(f'<rect x="{left}" y="{d - 13}" width="14" height="14" fill="{ORANGE}"/>' for d in dots)

    right, top, pitch = (left, y + 26, 52) if term.PHONE else (448, 52, 64)
    body += head(right, top, "Certifications", "ls certs")
    for i, (title, issuer) in enumerate(CERTS):
        line = top + 60 + i * pitch
        body += text(right, line, "✓", 18, ORANGE, 700) + display(right + 28, line, title, 17) + text(right + 28, line + 22, issuer, 14, SOFT)
    save("background", (line + 44) if term.PHONE else y - 16, body)


def projects():
    note = text(term.PAD, 100, f"{len(PROJECTS)} directories", 14, SOFT) + text(end(term.W - term.PAD, "★ featured", 14), 100, "★ featured", 14, SOFT)
    save("projects", 112, heading("Projects", "ls projects") + note)
    for star, name, brief, _ in PROJECTS:
        row = text(term.PAD, 22, star, 15) + text(term.PAD + 28, 22, name + "/", 15, INK, 700) + icon("link", term.W - term.PAD - 13, 11, 13, SOFT)
        row += text(term.PAD + 28, 43, brief, 14, SOFT) if term.PHONE else text(term.PAD + 262, 22, brief, 15, SOFT)
        save(f"project-{slug(name)}", 56 if term.PHONE else 34, row)


def wrap(items, width):
    """Fits the items on as few lines as possible, up to width characters each."""
    lines = [items[0]]
    for item in items[1:]:
        if len(lines[-1]) + len(item) + 3 <= width:
            lines[-1] += " · " + item
        else:
            lines.append(item)
    return lines


def skills(frames):
    css, art = film(frames["tree"], *((36, 76) if term.PHONE else (468, 78)), 5.8, 1.1, 28.56, "tree")
    top = 400 if term.PHONE else 102
    size, left = (13, term.PAD + 34) if term.PHONE else (14, term.PAD + 190)
    body, y, groups = text(term.PAD, top, "~/skills/", 15), top + 32, frames["skills"].items()
    for i, (name, items) in enumerate(groups):
        # On desktop, lines stop short of the tree until they are below it.
        right = 460 if not term.PHONE and y < 390 else term.W - term.PAD
        lines = wrap(items, int((right - left) / (size * ADVANCE)))
        first = y + 22 if term.PHONE else y
        after = first + len(lines) * 20 + 14
        body += f'<path d="M{term.PAD + 5} {y - 22}V{y - 5 if i == len(groups) - 1 else after - 22}M{term.PAD + 5} {y - 5}h20" stroke="{RULE}" fill="none"/>'
        body += text(term.PAD + 34, y, name + "/", 15, INK, 700)
        for n, line in enumerate(lines):
            body += text(left, first + n * 20, line, size, SOFT)
        y = after
    save("skills", y + 60, heading("Skills", "tree skills") + body + art + rule(y + 4) + prompt(y + 36), css)


def readme(skills):
    def image(name, alt, width="100%"):
        return (f'<picture><source media="(max-width: 600px)" srcset="assets/term/{name}-phone.svg">'
                f'<img src="assets/term/{name}.svg" width="{width}" align="top" alt="{escape(alt)}"></picture>')

    jobs = "; ".join(f"{role}, {title} ({dates})" for title, role, dates, _ in JOBS)
    certs = "; ".join(f"{title}, {issuer}" for title, issuer in CERTS)
    known = "; ".join(f"{name}: {', '.join(items)}" for name, items in skills.items())
    # Slices of one row must touch, so the tags have no space between them.
    parts = [image("header", "Kenny Reyes, software engineer, cloud and AI. Software Engineer Intern at Eden Ventures. Quezon City, Philippines.")]
    parts += [f'<a href="{url}">{image("link-" + slug(label), label, f"{100 / len(LINKS):g}%")}</a>' for _, label, url in LINKS]
    parts += [image("background", f"Experience. {jobs}. Certifications. {certs}")]
    parts += [f'<a href="{url}">{image("proof-" + slug(label), f"Verify the {label} certificate", f"{100 / len(PROOF):g}%")}</a>' for _, label, url in PROOF]
    parts += [image("projects", "Projects")]
    parts += [f'<a href="{url}">{image("project-" + slug(name), f"{name}: {brief}")}</a>' for _, name, brief, url in PROJECTS]
    parts += [image("activity", "Activity: contribution calendar of the past year, streaks, busiest weekdays and top languages")]
    parts += [image("skills", "Skills. " + known)]
    (ROOT / "README.md").write_text("<!-- Built by scripts/build.py. Edit the content there. -->\n<p>" + "".join(parts).replace("><", "\n><") + "</p>\n")


OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("*.svg"):
    if not old.name.startswith("activity"):  # Drawn by stats.py.
        old.unlink()
frames = json.loads(subprocess.run(
    ["node", "--experimental-strip-types", "--no-warnings", ROOT / "scripts/frames.mjs", PORTFOLIO],
    check=True, capture_output=True, text=True).stdout)
for phone in (False, True):
    if phone:
        term.use_phone()
    header(frames)
    strip("link", LINKS)
    strip("proof", PROOF)
    background()
    projects()
    skills(frames)
readme(frames["skills"])
for file in sorted(OUT.glob("*.svg")):
    print(f"{file.stat().st_size / 1024:7.0f} KB  {file.name}")
