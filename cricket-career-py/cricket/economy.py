"""Money: tax and agent fees, monthly bills, lifestyle, cars and property, support staff, charity and debt."""
from .data import *
from . import clock


def lifestyle(p):
    return LIFESTYLES[p.get("life", 0)]


def prestige(p):
    return sum(a[5] for a in ASSETS if a[0] in p.get("assets", []))


def staff_level(p, key):
    return p.get("staff", {}).get(key, 0)


def follower_bonus(p):
    return lifestyle(p)[2] + min(.5, prestige(p) / 200)


def sponsor_bonus(p):
    return lifestyle(p)[3] + min(.5, prestige(p) / 100)


def rest_bonus(p):
    return lifestyle(p)[4] + 6 * staff_level(p, "nutri")


def price_mult(p):
    """Prices of kit and rented homes rise with your career level."""
    return 1 + 1.5 * p["lv"]


def staff_fee(p, base):
    """Coaches and academies charge more as you rise."""
    return round(base * (1 + p["lv"]))


def salary(p, key):
    s = next(x for x in STAFF if x[0] == key)
    return round(PAY[p["lv"]] * s[3] * STAFF_K * staff_level(p, key))


def bills(p):
    """What you pay every 30 days."""
    b = {"life": round(PAY[p["lv"]] * lifestyle(p)[1]),
         "upkeep": sum(a[4] for a in ASSETS if a[0] in p.get("assets", [])),
         "staff": sum(salary(p, s[0]) for s in STAFF), "interest": round(p.get("debt", 0) * DEBT_INTEREST)}
    b["total"] = b["life"] + b["upkeep"] + b["staff"] + b["interest"]
    return b


def _ledger(p):
    f = p.setdefault("fin", {})
    f.setdefault("yr", int(p["date"][:4]))
    for k in ("gross", "tax", "agent", "bills"):
        f.setdefault(k, 0)
    f.setdefault("last", None)
    return f


def roll_year(p):
    f = _ledger(p)
    f["last"] = {k: f[k] for k in ("gross", "tax", "agent", "bills", "yr")}
    f.update(gross=0, tax=0, agent=0, bills=0, yr=int(p["date"][:4]) + 1)


def pay_income(p, gross):
    """Match fees and sponsor money arrive after tax and your agent's cut, and pay down any debt first."""
    tax, agent = round(gross * TAX_RATE[p["lv"]]), round(gross * AGENT_FEE)
    net = gross - tax - agent
    repay = min(p.get("debt", 0), max(0, net))
    p["debt"] = p.get("debt", 0) - repay
    f = _ledger(p)
    f["gross"] += gross; f["tax"] += tax; f["agent"] += agent
    return {"gross": gross, "tax": tax, "agent": agent, "debt_paid": repay, "net": net - repay}


def monthly(p):
    """Called every 30 days of game time: rent, upkeep, salaries and debt interest. Unpaid bills become debt."""
    b = bills(p)
    p["debt"] = p.get("debt", 0) + b["interest"]
    due = b["life"] + b["upkeep"] + b["staff"]
    paid = min(p["cash"], due)
    p["cash"] -= paid
    if due > paid:
        p["debt"] += due - paid
        p["log"].insert(0, f"You could not pay this month's bills: ₹{due - paid:,} was added to your debt.")
    _ledger(p)["bills"] += due
    for s in STAFF:                                      # support staff improve you a little every month
        lvl = staff_level(p, s[0])
        if s[0] == "psy" and lvl:
            p["a"]["mind"] = min(99, p["a"]["mind"] + .12 * lvl)
        if s[0] == "fit" and lvl:
            p["a"]["fit"] = min(99, p["a"]["fit"] + .10 * lvl)
    if p.get("debt", 0) == 0:
        p["debt_free"] = p.get("debt_free", 0) + 1
    else:
        p["debt_free"] = 0


# ---------- player choices ----------
def set_lifestyle(p, idx):
    if idx not in range(len(LIFESTYLES)):
        raise ValueError("Unknown lifestyle")
    p["life"] = idx
    return f"Lifestyle: {LIFESTYLES[idx][0]}. It costs ₹{bills(p)['life']:,} a month."


def buy_asset(p, aid):
    a = next((x for x in ASSETS if x[0] == aid), None)
    if not a:
        raise ValueError("Unknown asset")
    if aid in p["assets"]:
        raise ValueError("You already own that")
    if p.get("debt", 0) > 0:
        raise ValueError("Clear your debt before buying anything big")
    if p["cash"] < a[3]:
        raise ValueError(f"It costs ₹{a[3]:,}")
    p["cash"] -= a[3]
    p["assets"].append(aid)
    return f"You bought a {a[1]} for ₹{a[3]:,}. Upkeep ₹{a[4]:,} a month, prestige +{a[5]}."


def sell_asset(p, aid):
    a = next((x for x in ASSETS if x[0] == aid), None)
    if not a or aid not in p["assets"]:
        raise ValueError("You do not own that")
    got = round(a[3] * ASSET_RESALE)
    p["cash"] += got
    p["assets"].remove(aid)
    return f"Sold the {a[1]} for ₹{got:,} (about {int(ASSET_RESALE * 100)}% of what you paid)."


def set_staff(p, key, level):
    s = next((x for x in STAFF if x[0] == key), None)
    if not s or level not in range(STAFF_MAX + 1):
        raise ValueError("Unknown staff or level")
    p["staff"][key] = level
    return f"{s[1]}: level {level}" + (f", ₹{salary(p, key):,} a month." if level else " (let go).")


def donate(p, tier):
    if tier not in range(len(DONATIONS)):
        raise ValueError("Unknown donation")
    nxt = p.get("don_next")
    if nxt and clock.D(p["date"]) < clock.D(nxt):
        raise ValueError(f"You can donate again on {clock.pretty(nxt)}")
    cost, rep, fol = DONATIONS[tier]
    cost = round(cost * PAY[p["lv"]])
    if p["cash"] < cost:
        raise ValueError(f"That donation is ₹{cost:,}")
    p["cash"] -= cost
    p["rep"] += rep
    p["fol"] += int(p["fol"] * fol) + 50
    p["don_n"] = p.get("don_n", 0) + 1
    p["don_next"] = clock.iso(clock.D(p["date"]) + clock.dt.timedelta(days=DONATION_GAP_DAYS))
    p["news"].insert(0, f"{p['first']} {p['last']} donates ₹{cost:,} to charity.")
    return f"You donated ₹{cost:,}. Reputation +{rep}, and the fans noticed."


def snapshot(p):
    """Everything the Money screen needs."""
    f = _ledger(p)
    return {"bills": bills(p), "prestige": prestige(p), "tax_rate": TAX_RATE[p["lv"]], "agent": AGENT_FEE,
            "fin": {k: f[k] for k in ("gross", "tax", "agent", "bills", "yr")}, "last": f["last"],
            "salaries": {s[0]: salary(p, s[0]) for s in STAFF},
            "next_salary": {s[0]: round(PAY[p["lv"]] * s[3] * STAFF_K) for s in STAFF},
            "life_costs": [round(PAY[p["lv"]] * x[1]) for x in LIFESTYLES],
            "donation_costs": [round(d[0] * PAY[p["lv"]]) for d in DONATIONS]}
