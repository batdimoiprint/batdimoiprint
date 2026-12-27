# /// script
# dependencies = ["fonttools", "brotli"]
# ///
"""Draws assets/term/activity.svg from GitHub data. Runs daily in GitHub Actions.

Also writes the same numbers to assets/stats.json, which kennyreyes.dev reads.

Run: uv run scripts/stats.py   (needs an authenticated gh)

Uses only numbers that are the same for every viewer: the contribution calendar,
which includes private work as an anonymous count, and public repositories.
"""
import json
import subprocess
from collections import Counter
from datetime import date, timedelta

import term
from term import ADVANCE, INK, ORANGE, ROOT, RULE, SOFT, display, end, heading, save, text

USER = "batdimoiprint"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def query(body):
    run = subprocess.run(["gh", "api", "graphql", "-f", "query={" + body + "}"], check=True, capture_output=True, text=True)
    return json.loads(run.stdout)["data"]


def fetch():
    calendar = "contributionCalendar{weeks{contributionDays{date contributionCount}}}"
    first = query(f'''
      user(login:"{USER}"){{
        contributionsCollection{{contributionYears {calendar}}}
        repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){{
          nodes{{languages(first:20){{edges{{size node{{name}}}}}}}}}}}}
      search(type:ISSUE,query:"author:{USER} is:pr is:merged is:public"){{issueCount}}''')
    user = first["user"]
    years = user["contributionsCollection"]["contributionYears"]
    past = query(f'user(login:"{USER}"){{' + " ".join(
        f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{calendar}}}' for y in years) + "}")["user"]

    def days(collection):
        return {date.fromisoformat(d["date"]): d["contributionCount"]
                for week in collection["contributionCalendar"]["weeks"] for d in week["contributionDays"]}

    year = days(user["contributionsCollection"])
    today = max(year)
    every = {d: n for y in past.values() for d, n in days(y).items() if d <= today}
    sizes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    return year, every, sizes, first["search"]["issueCount"]


def runs(active, step):
    """Current and longest run of active dates. The latest one may still be empty."""
    longest = run = 0
    last = max(active)
    now = min(active)
    while now <= last:
        run = run + 1 if active[now] else 0
        longest = max(longest, run)
        now += step
    if not active[last]:
        last -= step
    current = 0
    while active.get(last):
        current += 1
        last -= step
    return current, longest


def bars(x, y, rows, cells, label, size=14):
    """Rows of (name, value, note) as bars made of blocks."""
    top = max(value for _, value, _ in rows) or 1
    body = ""
    for i, (name, value, note) in enumerate(rows):
        line = y + i * 22
        full = max(1, round(value / top * cells)) if value else 0
        start = x + label * size * ADVANCE
        body += text(x, line, name, size, INK, 650)
        body += text(start, line, "█" * full, size, ORANGE) if full else ""
        body += text(start + full * size * ADVANCE, line, "░" * (cells - full), size, RULE) if full < cells else ""
        body += text(start + (cells + 1) * size * ADVANCE, line, note, size, SOFT)
    return body


def heatmap(year, y):
    today = max(year)
    sunday = lambda d: d - timedelta(days=(d.weekday() + 1) % 7)
    weeks = 26 if term.PHONE else 53
    first = sunday(today) - timedelta(weeks=weeks - 1)
    pitch = (term.W - 2 * term.PAD) / weeks
    size = pitch * 0.88 / (2 * ADVANCE)
    busy = sorted(n for n in year.values() if n)
    # Quartiles of the active days, so one huge day does not flatten the rest.
    limits = [busy[len(busy) * q // 4] for q in (1, 2, 3)] if busy else [1, 1, 1]
    body, month, free = "", None, 0
    for week in range(weeks):
        x = term.PAD + week * pitch
        start = first + timedelta(weeks=week)
        if start.month != month and x >= free and week < weeks - 1:
            if month is not None or start.day <= 7:
                body += text(x, y, start.strftime("%b").lower(), 12, SOFT)
                free = x + 40
            month = start.month
        for n in range(7):
            day = start + timedelta(days=n)
            if day not in year:
                continue
            count = year[day]
            level = sum(count > limit for limit in limits) + 1 if count else 0
            extra = ' class="cursor"' if day == today else ""
            body += text(x, y + 18 + n * 15, "·░▒▓█"[level] * 2, size, ORANGE if count else RULE, 600, extra)
    return body


def hours(today):
    """Total coding hours and those of the last 30 days, from the file hours.py uploads."""
    data = json.loads((ROOT / "assets/hours.json").read_text())
    days = {date.fromisoformat(d): n / 60 for d, n in data["days"].items()}
    today = max(today, max(days))
    return data["baseline"] / 60 + sum(days.values()), [days.get(today - timedelta(days=29 - i), 0) for i in range(30)]


def coding(y, total, recent):
    """Total hours and a chart of the last 30 days."""
    PAD = term.PAD
    body = display(PAD, y, f"{total:,.0f}", 36, ORANGE) + text(PAD, y + 22, "coding hours, agents included", 13, SOFT)
    body += text(PAD, y + 42, f"{sum(recent[-7:]):.0f} in the last 7 days", 13, SOFT)
    side, width, base = (PAD, term.W - 2 * PAD, y + 124) if term.PHONE else (448, 364, y + 22)
    pitch, rows = width / 30, 4
    size = pitch * 0.85 / ADVANCE
    top = max(recent) or 1
    for i, hours in enumerate(recent):
        x, eighths = side + i * pitch, round(hours / top * rows * 8)
        if not eighths:
            body += text(x, base, "·", size, RULE)
        for row in range(-(-eighths // 8)):
            body += text(x, base - row * size, "▁▂▃▄▅▆▇█"[min(8, eighths - row * 8) - 1], size, ORANGE)
    body += text(side, base + 20, "last 30 days", 13, SOFT)
    peak = f"peak {top:.1f} h"
    return body + text(end(side + width, peak, 13), base + 20, peak, 13, SOFT), (180 if term.PHONE else 86)


def main():
    year, every, sizes, merged = fetch()
    streak, longest = runs(every, timedelta(days=1))
    weeks = Counter()
    for day, count in every.items():
        weeks[day - timedelta(days=day.weekday())] += count
    in_a_row, _ = runs({d: weeks[d] for d in weeks}, timedelta(weeks=1))
    weekday = Counter()
    for day, count in year.items():
        weekday[day.weekday()] += count
    total = sum(year.values())
    active = sum(1 for n in year.values() if n)
    best = max(year, key=year.get)
    known = sum(sizes.values()) or 1

    plural = lambda n, word: word if n == 1 else word + "s"
    tiles = [
        (f"{streak}", plural(streak, "day") + " streak"),
        (f"{longest}", plural(longest, "day") + " longest streak"),
        (f"{in_a_row}", plural(in_a_row, "week") + " in a row"),
        (f"{sum(every.values()):,}", "all-time contributions"),
    ]
    facts = [
        ("active days", f"{active} of {len(year)}"),
        ("best day", f"{year[best]} on {best:%b} {best.day}"),
        ("daily average", f"{total / len(year):.1f}"),
        ("public PRs merged", f"{merged:,}"),
    ]
    by_day = [(name, weekday[i], f"{weekday[i]:,}") for i, name in enumerate(DAYS)]
    languages = [(name, size, f"{size / known:.0%}") for name, size in sizes.most_common(7)]

    coded = hours(max(year)) if (ROOT / "assets/hours.json").exists() else None
    (ROOT / "assets/stats.json").write_text(json.dumps({
        "from": min(year).isoformat(), "to": max(year).isoformat(), "days": [year[d] for d in sorted(year)],
        "year": total, "all": sum(every.values()), "streak": streak, "longest": longest, "weeks": in_a_row,
        "languages": [[name, round(size / known, 3)] for name, size in sizes.most_common(7)],
        "hours": coded and {"total": round(coded[0]), "recent": [round(n, 1) for n in coded[1]]},
    }, separators=(",", ":")) + "\n")

    for phone in (False, True):
        if phone:
            term.use_phone()
        W, PAD = term.W, term.PAD
        body = heading("Activity", "git log --stat")
        body += text(PAD, 100, f"{total:,} " + ("in past year" if phone else "contributions in the past year"), 14, SOFT)
        legend = "less ·░▒▓█ more"
        body += text(end(W - PAD, legend, 14), 100, legend, 14, SOFT)
        body += heatmap(year, 130)
        y = 296
        for i, (number, label) in enumerate(tiles):
            columns = 2 if phone else 4
            x = PAD + i % columns * (W - 2 * PAD) / columns
            line = y + i // columns * 70
            body += display(x, line, number, 36, INK) + text(x, line + 22, label, 13, SOFT)
        y += 140 if phone else 72
        if coded:
            drawing, height = coding(y + 14, *coded)
            body += drawing
            y += height + 14
        body += text(PAD, y, "by weekday", 14, SOFT) + bars(PAD, y + 26, by_day, 20, 5)
        side = PAD if phone else 448
        y_side = y + 206 if phone else y
        body += text(side, y_side, "languages in public repos", 14, SOFT) + bars(side, y_side + 26, languages, 16 if phone else 18, 12)
        y = y_side + 206
        for i, (label, value) in enumerate(facts):
            x, line = (PAD, y + i * 22) if phone else (PAD + i % 2 * (448 - PAD), y + i // 2 * 22)
            width = W - 2 * PAD if phone else 364
            dots = "." * (int(width / (14 * ADVANCE)) - len(label) - len(value) - 2)
            body += text(x, line, label, 14, SOFT) + text(x + (len(label) + 1) * 14 * ADVANCE, line, dots, 14, RULE)
            body += text(end(x + width, value, 14), line, value, 14, INK, 650)
        save("activity", y + (4 if phone else 2) * 22 + 4, body)
    print(dict(streak=streak, longest=longest, weeks=in_a_row, total=total, active=active, merged=merged))


main()
