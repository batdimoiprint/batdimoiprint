#!/usr/bin/env python3
"""Counts coding hours per day from local Claude Code and Codex session logs.

Run: scripts/hours.py [--upload]

Every logged event counts, from the user or an agent. Events up to 15 minutes
apart in a session are one stretch of work, and parallel sessions count once.
Idle time before a session wakes itself, as with /loop, does not count. Only totals per
day are kept: no project names and no prompts. --upload also puts the totals in
assets/hours.json on GitHub, where stats.py reads them.

The logs get cleaned up over time, so a saved day never goes down.
"""
import base64
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

GAP = 15 * 60
START = date(2026, 10, 15)
# WakaTime's all-time total when it stopped on 14 October 2026.
BASELINE = 586 * 60 + 56
LEDGER = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "coding-hours/hours.json"
REPO, REMOTE, ACCOUNT = "batdimoiprint/batdimoiprint", "assets/hours.json", "batdimoiprint"


def logs():
    home, seen = Path.home(), set()
    roots = [p / "projects" for p in home.glob(".claude*") if p.is_dir()]
    roots += [home / ".codex/sessions", home / ".codex/archived_sessions"]
    for root in roots:
        real = root.resolve()
        if real.is_dir() and real not in seen:
            seen.add(real)
            yield from real.rglob("*.jsonl")


def stretches(since):
    """Start and end of every stretch of work from this moment on, in seconds."""
    for file in logs():
        try:
            if file.stat().st_mtime < since:
                continue
            with file.open("rb") as lines:
                last, idle = None, False
                for line in lines:
                    if b'"timestamp"' not in line:
                        continue
                    try:
                        event = json.loads(line)
                        time = int(datetime.fromisoformat(event["timestamp"]).timestamp())
                    except (ValueError, KeyError, TypeError):
                        continue
                    # After a finished turn, only automatic prompts start in the queue.
                    waited = idle and event.get("type") == "queue-operation"
                    if last is not None and since <= last < time <= last + GAP and not waited:
                        yield last, time
                    last = time
                    idle = event.get("type") == "system" and event.get("subtype") in ("turn_duration", "away_summary")
        except FileNotFoundError:
            continue  # A session was cleaned up during the scan.


def by_day(spans):
    seconds = defaultdict(int)
    done = 0
    for a, b in sorted(spans):
        a = max(a, done)  # Another session already covered this part.
        done = max(done, b)
        while a < b:  # Split a stretch that runs past midnight.
            day = datetime.fromtimestamp(a).date()
            midnight = int(datetime.combine(day + timedelta(days=1), datetime.min.time()).timestamp())
            seconds[day] += min(b, midnight) - a
            a = min(b, midnight)
    return {day.isoformat(): round(n / 60) for day, n in seconds.items()}


def upload(text):
    token = subprocess.run(["gh", "auth", "token", "--user", ACCOUNT], check=True, capture_output=True, text=True).stdout.strip()
    env = {**os.environ, "GH_TOKEN": token}
    url = f"repos/{REPO}/contents/{REMOTE}"
    old = subprocess.run(["gh", "api", url], capture_output=True, text=True, env=env)
    body = {"message": "chore(stats): update coding hours", "content": base64.b64encode(text.encode()).decode()}
    if old.returncode == 0:
        found = json.loads(old.stdout)
        if base64.b64decode(found["content"]).decode() == text:
            return print("already up to date")
        body["sha"] = found["sha"]
    elif "404" not in old.stderr:
        sys.exit(old.stderr)
    subprocess.run(["gh", "api", "-X", "PUT", url, "--input", "-"], input=json.dumps(body), check=True, stdout=subprocess.DEVNULL, text=True, env=env)
    print("uploaded")


def main():
    days = json.loads(LEDGER.read_text())["days"] if LEDGER.exists() else {}
    # Go back over the last saved days, since they may have been incomplete.
    first = max(START, date.fromisoformat(max(days)) - timedelta(days=2)) if days else START
    since = datetime.combine(first, datetime.min.time()).timestamp()
    for day, minutes in by_day(stretches(since)).items():
        days[day] = max(minutes, days.get(day, 0))
    text = json.dumps({"baseline": BASELINE, "days": dict(sorted(days.items()))}, indent=1) + "\n"
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    part = LEDGER.with_suffix(".tmp")
    part.write_text(text)
    part.replace(LEDGER)
    print(f"{(BASELINE + sum(days.values())) / 60:,.0f} hours in total, {sum(days.values()) / 60:,.0f} from {len(days)} logged days")
    if "--upload" in sys.argv:
        upload(text)


main()
