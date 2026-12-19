"""The wider world: rival players, rankings, social media, awards, sponsors, events, injuries, politics, staff."""
import math, random
from .data import *
from . import clock, economy

R = random.random
clamp = lambda v, a, b: max(a, min(b, v))
FMT_OFF = {"T10": "T20", "T20": "T20", "ODI": "ODI", "FC": "Test", "Test": "Test"}
FMT_K = {"T10": .45, "T20": .8, "ODI": 1.3, "FC": 1.6, "Test": 1.8}
EXPECT = {"T10": 20, "T20": 26, "ODI": 30, "FC": 28, "Test": 26}      # an average innings in that format


def sk(p, key):
    """Level (0 to 5) of a unique skill."""
    return p.get("sk", {}).get(key, 0)


def skill_cost(p, key):
    s = next((x for x in SKILLS if x[0] == key), None)
    if not s:
        raise ValueError("Unknown skill")
    lvl = sk(p, key)
    return round(s[4] * (lvl + 1) ** 2 * (1 + p["lv"] * 1.5) * diff(p)["cost"])


def upgrade_skill(p, key):
    """Pay money to level up a unique skill. Higher levels also need reputation."""
    s = next((x for x in SKILLS if x[0] == key), None)
    if not s:
        raise ValueError("Unknown skill")
    lvl = sk(p, key)
    if lvl >= SKILL_MAX:
        raise ValueError(f"{s[1]} is already at its maximum")
    need = 12 * lvl
    if p["rep"] < need:
        raise ValueError(f"You need {need} reputation for the next level of {s[1]}")
    cost = skill_cost(p, key)
    if p["cash"] < cost:
        raise ValueError(f"That costs ₹{cost:,}")
    p["cash"] -= cost
    p.setdefault("sk", {})[key] = lvl + 1
    return f"{s[1]} is now level {lvl + 1} (cost ₹{cost:,})."


def diff(p):
    return DIFFICULTY.get(p.get("diff"), DIFFICULTY["normal"])


# ---------- the world's players ----------
def _name(used):
    nm = f"{random.choice(FIRST)} {random.choice(LAST)}"
    while nm in used:
        nm = f"{random.choice(FIRST)} {random.choice(LAST)}"
    used.add(nm)
    return nm


def _rival(lv, used, age=None):
    o = 35 + lv * 4 + R() * 40
    f = int(20000 * (1 + lv * 3) * (.3 + R() * 1.4))
    return {"name": _name(used), "ovr": o, "p": o, "age": age or random.randint(19, 35), "role": random.choice("bbbwwa"),
            "nat": random.choice(NATIONS),
            "fol": f, "fp": f, "off": {k: random.gauss(0, 4) for k in ("T20", "ODI", "Test")}}


def make_rivals(lv, n=30):
    used = set()
    return [_rival(lv, used) for _ in range(n)]


def drift_rivals(p):
    """Ratings and followings keep moving: the young improve, veterans fade, form and fame fluctuate."""
    for r in p["riv"]:
        trend = .25 if r["age"] < 24 else -.3 if r["age"] > 33 else 0
        r["ovr"] = clamp(r["ovr"] + random.gauss(trend, .7), 30, 94)
        g = 1 + random.gauss(.003 + (r["ovr"] - 50) / 20000, .01) + (.12 if R() < .02 else 0)   # a viral moment
        r["fol"] = max(500, int(r["fol"] * g))


def rivals_new_year(p):
    used = {r["name"] for r in p["riv"]}
    for i, r in enumerate(p["riv"]):
        r["age"] += 1
        r["p"], r["fp"] = r["ovr"], r["fol"]
        if r["age"] >= 37 and R() < .6:          # retirement: a young newcomer takes the place
            p["riv"][i] = _rival(p["lv"], used, random.randint(18, 21))


def tally_round(p, fmt):
    """The world's players score runs and wickets as the season goes on (feeds the yearly awards)."""
    wt = p.setdefault("wt", {})
    for r in p["riv"]:
        if R() < .7:
            t = wt.setdefault(r["name"], {}).setdefault(fmt, {"runs": 0, "wk": 0})
            a = r["ovr"] + r["off"][FMT_OFF[fmt]]
            if r["role"] in "ba":
                t["runs"] += int(R() ** 1.6 * a * 1.1 * FMT_K[fmt])
            if r["role"] in "wa":
                t["wk"] += int(R() * a / 24 * (1.8 if fmt in ("FC", "Test") else 1))


def fmt_rating(p, f, ovr_value):
    s = p["fst"][f]
    if s["inn"] < 3:
        return ovr_value - 2
    return round(ovr_value + clamp((s["runs"] / s["inn"] - EXPECT[f]) / 5, -6, 8))


def ranking(p, ovr_value, f=None):
    me = f"{p['first']} {p['last']}"
    if f is None:
        rows = [[r["name"], round(r["ovr"]), False, round(r["ovr"] - r["p"], 1)] for r in p["riv"]]
        rows.append([me, ovr_value, True, round(ovr_value - p.get("ovr_p", ovr_value), 1)])
    else:
        k = FMT_OFF[f]
        rows = [[r["name"], round(r["ovr"] + r["off"][k]), False, round(r["ovr"] - r["p"], 1)] for r in p["riv"]]
        rows.append([me, fmt_rating(p, f, ovr_value), True, 0])
    return sorted(rows, key=lambda r: -r[1])


def rank_of(p, ovr_value):
    return 1 + sum(1 for r in p["riv"] if round(r["ovr"]) > ovr_value)


def social_rank(p):
    rows = [[r["name"], r["fol"], False, r["fol"] - r["fp"]] for r in p["riv"]]
    rows.append([f"{p['first']} {p['last']}", p["fol"], True, p["fol"] - p.get("fol_p", p["fol"])])
    return sorted(rows, key=lambda r: -r[1])


# ---------- world cricket awards (held each calendar year) ----------
def year_end(p, year):
    if p.get("retired") or not p.get("riv"):
        return
    from .engine import ovr
    o, me = ovr(p), f"{p['first']} {p['last']}"
    rows = []
    for r in p["riv"]:
        rows.append({"n": r["name"], "me": False, "age": r["age"], "ovr": r["ovr"], "fol": r["fol"], "f": p.get("wt", {}).get(r["name"], {})})
    rows.append({"n": me, "me": True, "age": p["age"], "ovr": o, "fol": p["fol"], "f": p["yr"]["f"]})
    runs = lambda x, fs=None: sum(v["runs"] for k, v in x["f"].items() if fs is None or k in fs)
    wk = lambda x: sum(v["wk"] for v in x["f"].values())
    rules = {"Cricketer of the Year": lambda x: runs(x) + 25 * wk(x) + 3 * x["ovr"] if runs(x) + wk(x) > 0 else -1,
             "Batsman of the Year": lambda x: runs(x), "Bowler of the Year": lambda x: wk(x),
             "All-rounder of the Year": lambda x: min(runs(x) / 30, wk(x)),
             "Test Batsman of the Year": lambda x: runs(x, ("Test",)), "ODI Batsman of the Year": lambda x: runs(x, ("ODI",)),
             "T20 Batsman of the Year": lambda x: runs(x, ("T20",)),
             "Emerging Player of the Year": lambda x: runs(x) + 25 * wk(x) if x["age"] <= 23 else -1,
             "Social Star of the Year": lambda x: x["fol"]}
    res = {}
    for award in AWARD_NAMES:
        best = max(rows, key=rules[award])
        if rules[award](best) <= 0:
            continue
        res[award] = {"name": best["n"], "me": best["me"]}
        if best["me"]:
            p["awards"].append(f"{year} World Cricket Awards: {award}")
            p["cash"] += PAY[p["lv"]] * 10
            p["rep"] += 10
            p["fol"] += int(p["fol"] * .05) + 500
            p["news"].insert(0, f"{me} wins {award} at the {year} World Cricket Awards!")
            p["log"].insert(0, f"You won {award} at the {year} World Cricket Awards!")
    alltime_year(p)
    p["wa"] = {"year": year, "res": res}
    p["wt"], p["yr"] = {}, {"f": {}}
    p["fol_p"] = p["fol"]
    check_achs(p, o)


# ---------- achievements ----------
def _hist_wc(p):
    return any(h["champ"] == h["team"] and h["name"] in ("ICC T20 World Cup", "ICC Cricket World Cup") for h in p["hist"])


def _won(p, name):
    return any(h["champ"] == h["team"] and h["name"].startswith(name) for h in p["hist"])


ACH_CHECK = {
    "National captain": lambda p, o: p["captain"] and p["season"]["kind"] == "national",
    "Series win": lambda p, o: any(h["champ"] == h["team"] and " vs " in h["name"] for h in p["hist"]),
    "Champions Trophy winner": lambda p, o: _won(p, "ICC Champions Trophy"),
    "World Test Championship winner": lambda p, o: _won(p, "World Test Championship"),
    "Hall of Fame inductee": lambda p, o: any("Hall of Fame" in a for a in p["awards"]),
    "Greatest cricketer in the world": lambda p, o: greatest(p),
    "Philanthropist": lambda p, o: p.get("don_n", 0) >= 3,
    "Property owner": lambda p, o: any(a.startswith("home") for a in p.get("assets", [])),
    "Supercar owner": lambda p, o: "car4" in p.get("assets", []),
    "Debt free for a year": lambda p, o: p.get("debt_free", 0) >= 12,
    "First fifty": lambda p, o: p["st"]["f50"] + p["st"]["f100"] >= 1, "First century": lambda p, o: p["st"]["f100"] >= 1,
    "First win": lambda p, o: p["st"]["won"] >= 1, "Five centuries": lambda p, o: p["st"]["f100"] >= 5,
    "1,000 career runs": lambda p, o: p["st"]["runs"] >= 1000, "5,000 career runs": lambda p, o: p["st"]["runs"] >= 5000,
    "10,000 career runs": lambda p, o: p["st"]["runs"] >= 10000,
    "T20 debut": lambda p, o: p["fst"]["T20"]["m"] >= 1, "ODI debut": lambda p, o: p["fst"]["ODI"]["m"] >= 1,
    "Test debut": lambda p, o: p["fst"]["Test"]["m"] >= 1, "Test century": lambda p, o: p["fst"]["Test"]["f100"] >= 1,
    "Ten Player of the Match awards": lambda p, o: p["st"]["pom"] >= 10, "100 matches": lambda p, o: p["st"]["m"] >= 100,
    "Captain": lambda p, o: p["captain"], "First title": lambda p, o: p["trophies"] >= 1,
    "Three titles": lambda p, o: p["trophies"] >= 3,
    "World award winner": lambda p, o: any("World Cricket Awards" in a for a in p["awards"]),
    "Orange Cap winner": lambda p, o: any("Orange Cap" in a for a in p["awards"]),
    "100,000 followers": lambda p, o: p["fol"] >= 100000, "1,000,000 followers": lambda p, o: p["fol"] >= 1000000,
    "Millionaire": lambda p, o: p["cash"] >= 1000000, "Crorepati": lambda p, o: p["cash"] >= 10000000,
    "International cricketer": lambda p, o: p["lv"] >= 5, "World Cup winner": lambda p, o: _hist_wc(p),
    "World number one": lambda p, o: rank_of(p, o) == 1, "Cricket legend": lambda p, o: legacy(p) >= 1000,
    "Social media champion": lambda p, o: p["fol"] >= max(r["fol"] for r in p["riv"]),
}


def check_achs(p, o):
    """Unlock achievements. Each pays its reward in cash the first time."""
    new = []
    for name, fn in ACH_CHECK.items():
        if name not in p["ach"] and fn(p, o):
            p["ach"].append(name)
            reward = ACH_REWARDS.get(name, 0)
            p["cash"] += reward
            label = f"{name} (+₹{reward:,})" if reward else name
            new.append(label)
            p["log"].insert(0, f"Achievement unlocked: {label}")
    return new


# ---------- in-match aftermath ----------
def after_match(p, m, won, rt):
    pr, pb = m["pr"], m["pb"]
    gain = int(((rt - 3) ** 2 * 8 + pr * 4 + m["x6"] * 15) * (1 + min(p["rep"], 500) / 120) * (1 + .25 * p["lv"]) * (1 + .1 * sk(p, "media") + economy.follower_bonus(p)))
    p["fol"] += gain
    if clock.D(p["date"]) - clock.D(p.get("lastpost", p["date"])) > clock.dt.timedelta(days=30):
        p["fol"] = int(p["fol"] * .98)                       # fans drift away if you are silent online
    nm, team = f"{p['first']} {p['last']}", (p.get("ct") or {}).get("team", "your team")
    if pr >= 100: h = f"CENTURY! {nm} blasts {pr} off {pb} as {team} {'win' if won else 'fall short'}"
    elif pr >= 50: h = f"{nm} hits a fine {pr} ({pb}); {team} {'win' if won else 'lose'}"
    elif m["out"] and pr == 0: h = f"Duck for {nm} as {team} {'still win' if won else 'slump'}"
    else: h = f"{team} {'beat' if won else 'lose to'} {m['opp']}; {nm} scores {pr}"
    p["news"].insert(0, h); del p["news"][25:]
    inj = 0
    if R() < clamp((.03 + (100 - p["en"]) / 700 + (60 - p["a"]["fit"]) / 1500) * diff(p)["inj"] * (1 - .08 * sk(p, "fitness") - .1 * economy.staff_level(p, "fit")), .01, .3):
        inj = random.randint(1, 4); p["inj"] = inj
        p["log"].insert(0, f"Injury! You will miss {inj} match(es).")
    if p.get("event") is None and R() < .25:
        p["event"] = random.randrange(len(EVENTS))
    return gain, inj


def apply_event(p, choice):
    if p.get("event") is None:
        raise ValueError("No event")
    ev = EVENTS[p["event"]]
    if choice not in range(len(ev["c"])):
        raise ValueError("bad choice")
    _, e, text = ev["c"][choice]
    p["cash"] = max(0, p["cash"] + e.get("cash", 0))
    p["en"] = clamp(p["en"] + e.get("en", 0), 0, 100)
    p["rep"] = max(0, p["rep"] + e.get("rep", 0))
    p["fol"] += e.get("fol", 0)
    for k in ("mind", "bat"):
        if k in e: p["a"][k] = min(99, p["a"][k] + e[k])
    p["event"] = None
    return text


def sign_sponsor(p, name):
    sp = next((x for x in SPONSORS if x[0] == name), None)
    if p.get("debt", 0) > 0:
        raise ValueError("Sponsors will not sign a player who owes money. Clear your debt first")
    if not sp or p["rep"] < sp[1] or p["fol"] < sp[1] * 100 or len(p["spons"]) >= 3 or any(s["name"] == name for s in p["spons"]):
        raise ValueError("Cannot sign that sponsor (they want enough reputation and followers)")
    p["spons"].append({"name": name, "pm": sp[3]})
    return f"Signed {name}: ₹{sp[3]:,} per match this season. Sponsors pay only per match played."


# ---------- social media ----------
def post(p):
    if p["en"] < 5:
        raise ValueError("Too tired to post")
    p["en"] -= 5
    p["lastpost"] = p["date"]
    gain = int((20 + R() * 60) * (1 + p["rep"] / 100) * (1 + .1 * sk(p, "media")))
    p["fol"] += gain
    if R() < .15:
        gain2 = gain * 2
        p["fol"] += gain2
        return f"Your post went viral: +{gain + gain2:,} followers."
    return f"New post: +{gain:,} followers."


def battle(p):
    """A trending battle against a bigger name: win followers and cash, or lose some of your following."""
    if p["en"] < 10:
        raise ValueError("A battle costs 10 energy")
    nxt = p.get("batt")
    if nxt and clock.D(p["date"]) < clock.D(nxt):
        raise ValueError(f"Next trending battle opens on {clock.pretty(nxt)}")
    rs = sorted(p["riv"], key=lambda r: r["fol"])
    above = [r for r in rs if r["fol"] >= p["fol"]][:3] or rs[-3:]
    rv = random.choice(above)
    form = sum(p["form"]) / len(p["form"]) if p["form"] else 5
    mine = p["rep"] / 60 + (form - 5) / 2 + R() * 1.5 + math.log10(p["fol"] + 10) / 3
    theirs = (rv["ovr"] - 50) / 18 + R() * 1.5 + math.log10(rv["fol"] + 10) / 3
    p["en"] -= 10
    p["lastpost"] = p["date"]
    p["batt"] = clock.iso(clock.D(p["date"]) + clock.dt.timedelta(days=7))
    if mine > theirs:
        gain = max(100, int(rv["fol"] * .02))
        p["fol"] += gain; rv["fol"] = int(rv["fol"] * .99); p["cash"] += PAY[p["lv"]] * 3
        p["news"].insert(0, f"{p['first']} {p['last']} beats {rv['name']} in a trending battle online!")
        return f"You won the trending battle against {rv['name']}: +{gain:,} followers and ₹{PAY[p['lv']] * 3:,}."
    loss = int(p["fol"] * .03)
    p["fol"] -= loss; rv["fol"] = int(rv["fol"] * 1.005)
    return f"{rv['name']} won the trending battle. You lost {loss:,} followers. Play well and try again next week."


def physio_cost(p):
    return max(500 * (p["lv"] + 1), round(PAY[p["lv"]] * .4))


def meet_cost(p):
    return max(300 * (p["lv"] + 1), round(PAY[p["lv"]] * .5))


def physio(p):
    cost = physio_cost(p)
    if p["inj"] <= 0 or p["cash"] < cost:
        raise ValueError("No injury to treat, or not enough cash")
    p["cash"] -= cost; p["inj"] -= 1
    return f"Physio session for ₹{cost:,}."


def legacy(p):
    s = p["st"]
    return round(s["runs"] / 10 + s["f100"] * 30 + s["wk"] * 5 + p["trophies"] * 50 + len(p["awards"]) * 25 + p["rep"] / 5
                 + economy.prestige(p) * 2 + p.get("don_n", 0) * 5)


# ---------- selection politics ----------
def sel_adj(p, ovr_value):
    """Selectors have tastes, and a rival is fighting for your place."""
    s = p["season"]
    pref, form = s["pref"], (sum(p["form"]) / len(p["form"]) if p["form"] else 5)
    adj = {"youth": .06 if p["age"] <= 23 else -.04, "veteran": .06 if p["age"] >= 29 else -.04,
           "form": (form - 5) / 25, "star": clamp((p["rep"] - REP_NEEDED[p["lv"]] - 20) / 600, -.07, .07)}[pref]
    adj -= clamp((s["rival"]["ovr"] - ovr_value) / 150, -.03, .1)
    if p.get("meet", 0) > 0:
        adj += .05
    return adj + diff(p)["sel"]


def meet_selectors(p):
    cost = meet_cost(p)
    if p["cash"] < cost:
        raise ValueError(f"A meeting costs ₹{cost:,}")
    if p.get("meet", 0) > 0:
        raise ValueError("You already have the selectors' attention")
    p["cash"] -= cost
    p["meet"] = 3
    return "You met the selectors. They will look on you more kindly for the next 3 matches."


def drift_rival(p, rt):
    r = p["season"]["rival"]
    r["ovr"] = clamp(r["ovr"] + random.gauss(0, .6) - (rt - 5) * .12, 25, 95)


# ---------- coaches, academies, captaincy ----------
def hire_coach(p, name):
    c = next((x for x in COACHES if x[0] == name), None)
    if not c or p["rep"] < c[4]:
        raise ValueError("You cannot hire that coach yet")
    p["coach"] = name
    return f"{name} hired: {int(c[2] * 100 - 100)}% faster training in their focus. Fee ₹{c[3]:,} per match."


def join_academy(p, name):
    a = next((x for x in ACADEMIES if x[0] == name), None)
    if not a or p["rep"] < a[4]:
        raise ValueError("You cannot join that academy yet")
    p["acad"] = name
    return f"Joined the {name}. Fee ₹{a[3]:,} per match; focus skills improve after every match."


def train_mult(p, key):
    c = next((x for x in COACHES if x[0] == p.get("coach")), None)
    return (c[2] if c and key in c[1] else 1.0) * diff(p)["train"]


def pay_staff(p):
    """Called after each match played: coach and academy fees, academy growth. Returns a note or ''."""
    notes = []
    for field, table, label in (("coach", COACHES, "coach"), ("acad", ACADEMIES, "academy")):
        item = next((x for x in table if x[0] == p.get(field)), None)
        if not item:
            continue
        fee = economy.staff_fee(p, item[3])
        if p["cash"] < fee:
            p[field] = None
            notes.append(f"You could not pay your {label}, so you left them.")
            continue
        p["cash"] -= fee
        if field == "acad":
            for k in item[1]:
                p["a"][k] = min(99, p["a"][k] + item[2] * (.5 + R()))
    return " ".join(notes)


def captain_response(p, accept):
    s = p["season"]
    if not s.get("cap_offer"):
        raise ValueError("No captaincy offer")
    s["cap_offer"] = False
    if accept:
        p["captain"] = True
        p["rep"] += 5
        return f"You are the captain of {s['my']}! You now choose your team and call the toss."
    return "You declined the captaincy."


# ---------- the all-time table: it moves as new stars rise and old records fade ----------
def alltime_init(p):
    p["alltime"] = [{"name": n, "pts": v, "prev": v, "ret": True, "legend": True} for n, v in LEGENDS]
    for r in p["riv"]:
        pts = int(max(0, r["ovr"] - 35) * (r["age"] - 17) * 15)
        p["alltime"].append({"name": r["name"], "pts": pts, "prev": pts, "ret": False, "legend": False})
    p["leg_p"] = legacy(p)


def alltime_year(p):
    """Each year: active stars add points, retired ones are frozen, and old legends slowly fade as the game moves on."""
    active = {r["name"]: r for r in p["riv"]}
    known = {a["name"] for a in p["alltime"]}
    for r in p["riv"]:
        if r["name"] not in known:
            p["alltime"].append({"name": r["name"], "pts": 0, "prev": 0, "ret": False, "legend": False})
    for a in p["alltime"]:
        a["prev"] = a["pts"]
        r = active.get(a["name"])
        if a["legend"]:
            a["pts"] = int(a["pts"] * .99)                              # an old legend's records are overtaken
        elif r:
            a["pts"] += int(max(0, r["ovr"] - 40) * 30 + random.randint(0, 300))
        else:
            a["ret"] = True
    p["leg_p"] = legacy(p)


def hall(p):
    me = f"{p['first']} {p['last']}"
    rows = [[a["name"], a["pts"], False, a["pts"] - a["prev"]] for a in p.get("alltime", []) if a["name"] != me]
    rows.append([me, legacy(p), True, legacy(p) - p.get("leg_p", legacy(p))])
    return sorted(rows, key=lambda r: -r[1])


def greatest(p):
    """The greatest cricketer in the world: more legacy points than anyone in the all-time table."""
    mine = legacy(p)
    others = [a["pts"] for a in p.get("alltime", []) if a["name"] != f"{p['first']} {p['last']}"]
    return mine >= 3000 and bool(others) and mine > max(others)


def titles(p, ovr_value):
    out = []
    if rank_of(p, ovr_value) == 1: out.append("World Number One")
    for f in ("T20", "ODI", "Test"):
        rows = ranking(p, ovr_value, f)
        if rows and rows[0][2]: out.append(f"World No.1 in {f}")
    if greatest(p): out.append("Greatest Cricketer in the World")
    if any("Hall of Fame" in a for a in p["awards"]): out.append("ICC Hall of Fame")
    if p["captain"]: out.append("Captain" if p["season"]["kind"] != "national" else "National Captain")
    return out


# ---------- captaincy request ----------
def captain_block(p):
    """Why you cannot ask for the captaincy right now ('' if you can)."""
    s, need = p["season"], REP_NEEDED[p["lv"]] + 10
    if p["captain"]: return "You are already the captain"
    if s.get("cap_offer"): return "The board has already offered you the armband"
    if s.get("cap_try"): return "You have already asked this competition"
    if not s["my"] or p["lv"] < 2 or p["age"] < 20 or p["rep"] < need:
        return f"The board want a player of level 2 or above, age 20+, with reputation {need}"
    return ""


def request_captaincy(p):
    s = p["season"]
    need = REP_NEEDED[p["lv"]] + 10
    block = captain_block(p)
    if block:
        raise ValueError(block)
    s["cap_try"] = True
    ok = R() < clamp(.25 + (p["rep"] - need) / 200 + p["a"]["mind"] / 300 + .05 * sk(p, "captain"), .1, .9)
    if ok:
        p["captain"] = True; p["rep"] += 5
        return f"The board agreed: you are the captain of {s['my']}!"
    return "The board turned you down this time. Build your reputation and try again next competition."


# ---------- retirement ----------
def retire(p, force=False):
    if p["retired"]:
        raise ValueError("You have already retired")
    if p["age"] < RETIRE_AGE and not force:
        raise ValueError(f"You can retire from age {RETIRE_AGE}")
    p["retired"], p["cur"] = True, None
    bonus = legacy(p) * 500
    p["cash"] += bonus
    msg = ["Retired. " + (f"A testimonial match raised ₹{bonus:,}." if bonus else "")]
    if legacy(p) >= 600 and not any("Hall of Fame" in a for a in p["awards"]):
        p["awards"].append("ICC Hall of Fame: inducted at retirement")
        p["news"].insert(0, f"{p['first']} {p['last']} is inducted into the ICC Hall of Fame!")
        msg.append("You were inducted into the ICC Hall of Fame!")
    for a in check_achs(p, 0 if False else _ovr(p)):
        msg.append(f"Achievement: {a}")
    p["log"].insert(0, " ".join(msg))
    return " ".join(msg)


def _ovr(p):
    from .engine import ovr
    return ovr(p)
