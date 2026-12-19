"""In-game calendar: dates, birthdays, ageing."""
import datetime as dt
import random

START_DATE = "2026-12-05"
D = dt.date.fromisoformat


def iso(d):
    return d.isoformat()


def age_on(dob, date):
    d, b = D(date), D(dob)
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))


def make_dob(age, date=START_DATE):
    d = D(date)
    try:
        b = d.replace(year=d.year - age)
    except ValueError:                      # 29 Feb
        b = d.replace(year=d.year - age, day=28)
    return iso(b - dt.timedelta(days=random.randint(0, 364)))


def next_on(date, month, day):
    x = D(date)
    c = dt.date(x.year, month, day)
    return iso(c if c >= x else dt.date(x.year + 1, month, day))


def pretty(date):
    d = D(date)
    return f"{d.day} {d.strftime('%b %Y')}"


def tick(p, days):
    """Move the calendar forward. Birthdays change age: youth improves, veterans decline."""
    old_year = p["date"][:4]
    p["date"] = iso(D(p["date"]) + dt.timedelta(days=days))
    p["bill_acc"] = p.get("bill_acc", 0) + days             # rent, upkeep and salaries fall due every 30 days
    while p["bill_acc"] >= 30:
        p["bill_acc"] -= 30
        from . import economy
        economy.monthly(p)
    if p["date"][:4] != old_year:                       # a calendar year ended: the World Cricket Awards are held
        from . import world, economy
        world.year_end(p, int(old_year))
        economy.roll_year(p)
    new = age_on(p["dob"], p["date"])
    if new > p["age"]:
        p["age"] = new
        p["log"].insert(0, f"Happy birthday! You turn {new}.")
        for k in p["a"]:
            if new >= 33:
                p["a"][k] = max(10, p["a"][k] - random.random() * .8 * (new - 31) / 2)
            elif new <= 24:
                p["a"][k] = min(99, p["a"][k] + random.random() * .6)
