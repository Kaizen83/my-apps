import secrets

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "dong"
KEYS = ('groups',)


def initial():
    return {"app": APP, "groups": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def balances(group):
    """Positive: should receive. Shares are split in whole tomans, the total stays exact."""
    result = {m: 0 for m in group["members"]}
    for e in group["expenses"]:
        people = [p for p in e["for"] if p in result]
        if not people or e["who"] not in result:
            continue
        result[e["who"]] += e["amount"]
        share, rest = divmod(e["amount"], len(people))
        for i, p in enumerate(people):
            result[p] -= share + (1 if i < rest else 0)
    return result


def transfers(group):
    """Who pays whom, with few payments."""
    rest = balances(group)
    pay = []
    while True:
        debtor = min(rest, key=rest.get, default=None)
        creditor = max(rest, key=rest.get, default=None)
        if debtor is None or rest[debtor] >= 0:
            return pay
        amount = min(-rest[debtor], rest[creditor])
        pay.append((debtor, creditor, amount))
        rest[debtor] += amount
        rest[creditor] -= amount


def draw(names, count):
    return secrets.SystemRandom().sample(names, min(max(count, 1), len(names)))
