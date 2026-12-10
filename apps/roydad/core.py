"""Tournaments, seating and turn timers."""
import secrets

import records
from records import new_id, number

APP = "roydad"
KEYS = ("cups", "events", "kids")


def initial():
    return {"app": APP, "cups": [], "events": [], "kids": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def shuffled(items):
    return secrets.SystemRandom().sample(items, len(items))


def league(teams):
    """Round robin: everyone meets once."""
    ring = list(teams) + ([None] if len(teams) % 2 else [])
    matches = []
    for round_number in range(1, len(ring)):
        for i in range(len(ring) // 2):
            a, b = ring[i], ring[-1 - i]
            if a and b:
                matches.append({"round": round_number, "a": a, "b": b, "sa": None, "sb": None})
        ring = [ring[0], ring[-1], *ring[1:-1]]
    return matches


def table(cup):
    """(team, played, points, goal difference); win 3, draw 1."""
    rows = {t: [0, 0, 0] for t in cup["teams"]}
    for m in cup["matches"]:
        if m["sa"] is None:
            continue
        for team, own, other in ((m["a"], m["sa"], m["sb"]), (m["b"], m["sb"], m["sa"])):
            rows[team][0] += 1
            rows[team][1] += 3 if own > other else 1 if own == other else 0
            rows[team][2] += own - other
    return sorted(((t, *v) for t, v in rows.items()), key=lambda r: (-r[2], -r[3], r[0]))


def knockout(teams):
    """First round; teams without an opponent go through."""
    size = 1
    while size < len(teams):
        size *= 2
    byes = size - len(teams)
    matches = [{"round": 1, "a": t, "b": None, "sa": None, "sb": None} for t in teams[:byes]]
    rest = teams[byes:]
    matches += [{"round": 1, "a": rest[i], "b": rest[i + 1], "sa": None, "sb": None} for i in range(0, len(rest), 2)]
    return matches


def winner(match):
    if match["b"] is None:
        return match["a"]
    if match["sa"] is None or match["sa"] == match["sb"]:
        return None
    return match["a"] if match["sa"] > match["sb"] else match["b"]


def advance(cup):
    """Build the next knockout round when the last one is complete. Returns the champion or None."""
    last = max(m["round"] for m in cup["matches"])
    winners = [winner(m) for m in cup["matches"] if m["round"] == last]
    if any(w is None for w in winners):
        return None
    if len(winners) == 1:
        return winners[0]
    cup["matches"] += [{"round": last + 1, "a": winners[i], "b": winners[i + 1], "sa": None, "sb": None}
                       for i in range(0, len(winners), 2)]
    return None


def parse_guests(text):
    """One per line: name | group (optional)."""
    guests = []
    for line in text.splitlines():
        name, _, group = (p.strip() for p in line.partition("|"))
        if name:
            guests.append((name, group))
    return guests


def seat(guests, tables, seats):
    """Keep groups together where possible. Largest groups first, into the emptiest fitting table."""
    if len(guests) > tables * seats:
        raise ValueError(f"{len(guests)} مهمان در {tables * seats} صندلی جا نمی‌شوند")
    groups = {}
    for i, (name, group) in enumerate(guests):
        groups.setdefault(group or f"\0{i}", []).append(name)
    plan = [[] for _ in range(tables)]
    for members in sorted(groups.values(), key=len, reverse=True):
        while members:
            fitting = [t for t in plan if seats - len(t) >= len(members)]
            target = min(fitting, key=len) if fitting else min(plan, key=len)
            part = members[: seats - len(target)]
            target.extend(part)
            members = members[len(part):]
    return plan
