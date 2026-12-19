"""Career + match engine (T10, T20, ODI, first-class, Test). All state is plain dicts so it saves as JSON."""
import random
from .data import *
from . import league, world, clock, economy as econ, goals

R = random.random
clamp = lambda v, a, b: max(a, min(b, v))
FMT_KEYS = ["T10", "T20", "ODI", "FC", "Test"]
INNINGS_BIAS = .80                     # long formats: your side's edge over a neutral .75
RUN_T = (.82, 1.12, 1.38, 1.72)           # how good a delivery-shot combination must be to score 1, 2, 4 and 6 runs
blank_stats = lambda: {"m": 0, "inn": 0, "no": 0, "runs": 0, "balls": 0, "hs": 0, "f50": 0, "f100": 0,
                       "x4": 0, "x6": 0, "wk": 0, "won": 0, "lost": 0, "draw": 0, "pom": 0}


# ---------- player ----------
def new_player(first, last, age, role, bat_hand, bowl_style, nation="India", difficulty="normal"):
    age = int(clamp(age, 16, 19))
    bt = role in ("Opening batsman", "Middle-order batsman", "Finisher", "Wicketkeeper")
    bw = "bowler" in role
    b = lambda: 22 + R() * 8
    return {
        "first": first[:20] or "Player", "last": last[:20] or "One", "age": age, "dob": clock.make_dob(age),
        "date": clock.START_DATE, "nation": nation if nation in NATIONS else "India",
        "role": role if role in ROLES else ROLES[0], "bh": bat_hand, "bs": bowl_style,
        "lv": 0, "rep": 0, "xp": 0, "en": 100, "m": 0, "cash": 500, "home": 0, "hl": 0,
        "gear": {g[0]: {"t": 0, "left": 0} for g in GEAR},
        "a": {"bat": b() + (8 if bt else 0), "tim": b() + (6 if bt else 0),
              "pow": b() + (9 if role == "Finisher" else 0),
              "bow": b() + (14 if bw else 8 if role == "All-rounder" else -8),
              "fld": b() + (8 if role == "Wicketkeeper" else 0), "fit": b() + 4, "mind": b() + 3},
        "st": blank_stats(), "fst": {f: blank_stats() for f in FMT_KEYS},
        "form": [], "ach": [], "log": ["Career begins."], "fol": 120, "news": [], "awards": [], "hist": [],
        "spons": [], "inj": 0, "promo": None, "trophies": 0, "cal_i": None, "ss": {"runs": 0, "wk": 0, "m": 0},
        "ct": None, "cts": {}, "event": None, "retired": False, "season": None, "riv": [], "captain": False,
        "toss": None, "meet": 0, "coach": None, "acad": None, "cur": None,
        "diff": difficulty if difficulty in DIFFICULTY else "normal", "sk": {}, "yr": {"f": {}}, "wt": {}, "lastpost": clock.START_DATE,
        "batt": None, "fol_p": 120, "wa": None, "alltime": [], "leg_p": 0,
        "life": 0, "assets": [], "staff": {}, "debt": 0, "fin": {}, "don_n": 0, "don_next": None, "debt_free": 0, "bill_acc": 0,
    }


def ovr(p):
    a = p["a"]
    bat = (a["bat"] + a["tim"] + a["pow"]) / 3 * .85 + a["mind"] * .15
    bowl = a["bow"] * .7 + a["fld"] * .15 + a["fit"] * .15
    if "bowler" in p["role"]:
        return round(bowl)
    if p["role"] == "All-rounder":
        return round((bat + bowl) / 2)
    return round(bat * .9 + a["fld"] * .1)


def gear_bonus(p):
    return sum(g[2][p["gear"][g[0]]["t"] - 1][1] for g in GEAR if p["gear"][g[0]]["left"] > 0 and p["gear"][g[0]]["t"] > 0)


def home_idx(p):
    return p["home"] if p["hl"] > 0 else 0


def selection_chance(p):
    form = (sum(p["form"]) / len(p["form"]) - 5) if p["form"] else 0
    o = ovr(p)
    return clamp(.5 + (o - (OVR_NEEDED[p["lv"]] + 6)) / 50 + form / 12 + (p.get("ct") or {}).get("sel", 0)
                 + world.sel_adj(p, o), .12, .97)


def ensure(p):
    """Fill fields missing in older saves and make sure a season exists."""
    for k, v in (("cash", 500), ("home", 0), ("hl", 0), ("nation", "India"), ("fol", 120), ("news", []), ("awards", []),
                 ("hist", []), ("spons", []), ("inj", 0), ("promo", None), ("trophies", 0), ("ct", None),
                 ("cts", {}), ("event", None), ("retired", False), ("season", None), ("riv", []), ("date", clock.START_DATE),
                 ("captain", False), ("toss", None), ("meet", 0), ("coach", None), ("acad", None), ("cur", None),
                 ("diff", "normal"), ("sk", {}), ("cal_i", None), ("alltime", []), ("leg_p", 0), ("life", 0), ("assets", []), ("staff", {}), ("debt", 0), ("fin", {}), ("don_n", 0),
                 ("don_next", None), ("debt_free", 0), ("bill_acc", 0), ("yr", {"f": {}}), ("wt", {}), ("batt", None), ("wa", None)):
        p.setdefault(k, v)
    if "dob" not in p:
        p["dob"] = clock.make_dob(p["age"], p["date"])
    for k, v in blank_stats().items():
        p["st"].setdefault(k, v)
    old_save = "fst" not in p                                          # only the very first version had no per-format stats
    fst = p.setdefault("fst", {})
    for f in FMT_KEYS:
        fst.setdefault(f, blank_stats())
        if old_save and f == "T20" and p["st"]["m"] > 0:               # that version only played T20
            fst[f] = dict(p["st"])
    if p["st"]["m"] != sum(v["m"] for v in fst.values()):              # repair saves hit by an earlier migration bug
        for k in blank_stats():
            p["st"][k] = max(v[k] for v in fst.values()) if k == "hs" else sum(v[k] for v in fst.values())
    p.setdefault("ss", {"runs": 0, "wk": 0, "m": 0})
    g = p.setdefault("gear", {})
    for x in GEAR:
        if not isinstance(g.get(x[0]), dict):
            g[x[0]] = {"t": 0, "left": 0}
    p.setdefault("lastpost", p["date"]); p.setdefault("fol_p", p["fol"])
    ct = p["ct"]
    if ct and ct.get("slot") and p["cts"].get(ct["slot"], {}).get("team") == ct["team"]:
        p["ct"] = p["cts"][ct["slot"]]               # one shared object again after loading from JSON
    econ._ledger(p)                                                    # finance ledger always has its fields
    if len(p["riv"]) < 30 or any("role" not in r or "off" not in r or "nat" not in r for r in p["riv"]):
        p["riv"] = world.make_rivals(p["lv"])        # older saves get the bigger world
        p["alltime"] = []
    if not p["alltime"]:
        world.alltime_init(p)
    s = p["season"]
    if s is None or "fmt" not in s:
        p["season"] = None
        league.new_season(p, ovr(p))
    return p


def view(p):
    """Player dict plus derived fields for the UI (big internals stay on the server)."""
    o = ovr(p)
    d = {k: v for k, v in p.items() if k not in ("season", "riv", "dob", "cur", "cts")}
    d.update(ovr=o, sel=round(selection_chance(p) * 100), gb=round(gear_bonus(p), 1), home_i=home_idx(p),
             season=league.sview(p), fixture=league.fixture(p), legacy=world.legacy(p), date_txt=clock.pretty(p["date"]),
             rank=world.rank_of(p, o), money=econ.snapshot(p), pm=econ.price_mult(p), rest_gain=rest_gain(p), milestones=goals.milestones(p),
             coach_fees={x[0]: econ.staff_fee(p, x[3]) for x in COACHES}, acad_fees={x[0]: econ.staff_fee(p, x[3]) for x in ACADEMIES},
             physio_cost=world.physio_cost(p), meet_cost=world.meet_cost(p), cap_block=world.captain_block(p), batt_txt=clock.pretty(p["batt"]) if p.get("batt") else "", titles=world.titles(p, o), can_retire=p["age"] >= RETIRE_AGE, rest_cost=rest_cost(p), train_cost=train_cost(p), skill_costs={x[0]: world.skill_cost(p, x[0]) for x in SKILLS}, req=world.diff(p)["req"], calendar=league.upcoming(p), event_obj=EVENTS[p["event"]] if p["event"] is not None else None)
    return d


def next_season(p):
    if p["season"]["ph"] != "done" or p["retired"]:
        raise ValueError("The season is not over yet")
    p["ovr_p"] = ovr(p)
    league.new_season(p, ovr(p))


def retire(p):
    return world.retire(p)


# ---------- off-field actions (time passes) ----------
def train_cost(p):
    return round(max(TRAIN_COST * (1 + p["lv"]), PAY[p["lv"]] * .15) * world.diff(p)["cost"])


def train(p, key):
    """Training costs energy, a day, and money."""
    if key not in p["a"] or p["en"] < 20:
        return None
    if p["cash"] < train_cost(p):
        raise ValueError(f"A training session costs ₹{train_cost(p):,}. You do not have enough cash.")
    p["cash"] -= train_cost(p)
    gain = (.8 + R() * .8) * (1.25 - p["a"][key] / 100) * world.train_mult(p, key)
    p["a"][key] = min(99, p["a"][key] + gain)
    p["en"] -= 20
    clock.tick(p, 1)
    return gain


def rest_cost(p):
    return round(max(REST_COST * (1 + p["lv"]), PAY[p["lv"]] * .12) * world.diff(p)["cost"])


def rest_gain(p):
    return 40 + HOMES[home_idx(p)][2] + econ.rest_bonus(p)


def rest(p):
    """Energy recharge costs money, more as you rise."""
    c = rest_cost(p)
    if p["cash"] < c:
        raise ValueError(f"A rest costs ₹{c:,}. You do not have enough cash.")
    p["cash"] -= c
    p["en"] = min(100, p["en"] + rest_gain(p))
    clock.tick(p, 1)


def buy(p, key):
    """'home:2' rents that home for HOME_MATCHES matches; 'bat:1' buys that tier of kit for its match limit."""
    kind, _, tier = key.partition(":")
    if not tier.isdigit():
        return None
    tier = int(tier)
    pm = econ.price_mult(p)
    if kind == "home":
        if tier not in range(1, len(HOMES)) or p["cash"] < round(HOMES[tier][1] * pm):
            return None
        p["cash"] -= round(HOMES[tier][1] * pm)
        p["home"], p["hl"] = tier, HOME_MATCHES
        return f"{HOMES[tier][0]} (rented for {HOME_MATCHES} matches)"
    g = next((x for x in GEAR if x[0] == kind), None)
    if not g or tier not in range(len(g[2])) or p["cash"] < round(g[2][tier][0] * pm):
        return None
    p["cash"] -= round(g[2][tier][0] * pm)
    p["gear"][kind] = {"t": tier + 1, "left": g[2][tier][2]}
    return f"{g[3][tier]} (lasts {g[2][tier][2]} matches)"


# ---------- toss ----------
def toss(p, call):
    """The captain calls the toss. Winning it lets you choose to bat or chase."""
    if not p["captain"] or league.fixture(p) is None or p["cur"] is not None:
        raise ValueError("Only the captain calls the toss before a match")
    if call not in ("heads", "tails"):
        raise ValueError("Call heads or tails")
    coin = random.choice(["heads", "tails"])
    p["toss"] = {"call": call, "coin": coin, "won": call == coin}
    return p["toss"]


# ---------- match ----------
def _auto_ball(tf=1.0, rf=1.0, wp=.05):
    r = 1 - (1 - R()) ** (tf * rf)           # stronger side scores a little faster
    runs = 0 if r < .42 else 1 if r < .78 else 2 if r < .84 else 4 if r < .94 else 6
    return runs, R() < wp / tf


def _phase(m):
    pp = FORMATS[m["fmt"]]["pp"]
    if m["mode"] == "innings":
        return "Session play"
    return "Powerplay" if m["balls"] < m["nb"] * pp else "Death overs" if m["balls"] >= m["nb"] * .8 else "Middle overs"


def _next_ball(m):
    pace = R() < .6
    ln = (["Full", "Good length", "Short", "Yorker"] if pace else ["Flighted", "Good length", "Short"])
    m["b"] = {"pace": pace, "ln": random.choice(ln), "who": random.choice(m["bowlers"]) if m.get("bowlers") else "",
              "sp": round(125 + R() * 20) if pace else round(75 + R() * 20), "st": m["os"] + R() * 16 - 6}
    m["phase"] = _phase(m)


def _matches(shot, ln):
    return ((shot == 1 and ln in ("Good length", "Full", "Flighted")) or (shot == 2 and ln == "Short")
            or (shot == 3 and ln in ("Full", "Flighted")) or (shot == 0 and ln in ("Yorker", "Good length")))


def start_match(p, auto=False, choice=None, xi="balanced"):
    """Returns the match dict, or None if the player is left out (the game is then simulated)."""
    fx = league.fixture(p)
    if fx is None or p["retired"]:
        raise ValueError("No match to play right now")
    if p["inj"] > 0:
        raise ValueError("You are injured. Rest, see the physio, or sit out the round.")
    if p["cur"] is not None and not p["cur"]["done"]:
        raise ValueError("A match is already in progress")
    s = p["season"]
    F = FORMATS[s["fmt"]]
    D = world.diff(p)
    my_s, opp_s = s["str"][s["my"]], s["str"][fx["opp"]] + D["opp"]      # the harder the difficulty, the stronger the opposition
    if p["meet"] > 0:
        p["meet"] -= 1
    if p["en"] <= 0:                                           # no energy: you cannot play, the team goes on without you
        res = "D" if F.get("multi") and R() < .25 else ("W" if R() < league.pwin(s, s["my"], fx["opp"], D["opp"]) else "L")
        p["form"] = (p["form"] + [3])[-5:]
        p["toss"] = None
        p["log"].insert(0, f"You were too exhausted to play against {fx['opp']}, so the match was skipped. Recharge before the next one.")
        league.after_match(p, res)
        return None
    if not p["captain"] and R() > selection_chance(p):        # captains always play
        res = "D" if F.get("multi") and R() < .25 else ("W" if R() < league.pwin(s, s["my"], fx["opp"], D["opp"]) else "L")
        p["form"] = (p["form"] + [4])[-5:]
        p["toss"] = None
        p["log"].insert(0, f"Left out of the XI against {fx['opp']}. A fit, in-form player is picked more often.")
        league.after_match(p, res)
        return None
    xi = xi if p["captain"] and xi in XIS else "balanced"
    tf = clamp(1 + (my_s - opp_s) / 60 + (.08 if xi == "batting" else 0) + (.02 * world.sk(p, "captain") if p["captain"] else 0), .75, 1.4)
    otf = clamp(1 + (opp_s - my_s) / 60 - (.08 if xi == "bowling" else 0), .65, 1.25)
    nb = F["balls"]
    # toss: the captain chooses if they won it; otherwise it is decided for you
    tw = p.get("toss")
    if p["captain"] and tw and tw["won"] and choice in ("bat", "field"):
        bat_first = choice == "bat"
    else:
        bat_first = R() < .5
    p["toss"] = None
    mode = "innings" if F.get("multi") else "limited"
    m = {"fmt": s["fmt"], "mode": mode, "nb": nb, "rf": F["rf"], "wp": F["wp"], "bat_first": bat_first or mode == "innings",
         "target": None, "balls": 0, "score": 0, "wk": 0, "pr": 0, "pb": 0, "out": False, "log": [], "xi": xi,
         "f": .7 + .3 * p["en"] / 100, "os": max(15, opp_s - 8 + R() * 4), "tf": tf, "otf": otf, "done": False,
         "x4": 0, "x6": 0, "res": None, "opp": fx["opp"], "label": fx["label"], "opp_score": None, "opp_w": None,
         "bowlers": [n for n, r in s["riv"].items() if r["t"] == fx["opp"] and r["k"] == "w"]}
    if mode == "limited" and not bat_first:
        m["target"] = round((nb / 120) * (F["tb"] + (s["lv_eff"] * 3.5 + (opp_s - my_s) * .5 + R() * 30) * F["rf"]))
    eb = round(ENTRY_BALL[p["role"]] * (nb / 120 if mode == "limited" else .5))
    if eb:
        m["balls"] = eb
        m["score"] = round(eb * 1.1 * F["rf"] * (.7 + R() * .4) * tf)
        m["wk"] = min(5, eb // max(1, nb // 5) + (1 if R() < .3 else 0))
        m["log"].insert(0, f"You walk in at {m['score']}/{m['wk']} after {eb} balls.")
    m["log"].insert(0, ("You bat first." if m["bat_first"] else "You are chasing.") + (f" XI: {xi}." if p["captain"] else ""))
    p["en"] = max(0, p["en"] - max(15, 25 - 2 * world.sk(p, "fitness")))
    _next_ball(m)
    if auto:
        sim_rest(p, m)
    return m


def sit_out(p):
    """Skip the round (only when injured): the team plays without you."""
    fx = league.fixture(p)
    if fx is None:
        raise ValueError("There is no match to sit out right now")
    if p["inj"] <= 0:
        raise ValueError("You can only sit out while injured")
    p["inj"] -= 1
    s = p["season"]
    w = league.sim_game(s, s["my"], fx["opp"], world.diff(p)["opp"])
    league.after_match(p, "D" if w is None else "W" if w == s["my"] else "L")


def sim_rest(p, m):
    while not m["done"]:
        play(p, m, random.choice([1, 2, 3]) if m["mode"] == "limited" else random.choice([0, 1, 1, 2]), .4 + R() * .5)


def play(p, m, shot, q):
    """One delivery to the player. q = timing quality 0..1."""
    a, S = p["a"], lambda k: world.sk(p, k)
    q = min(1.0, q + .03 * S("timing"))
    sk = (a["bat"] * .4 + a["tim"] * .3 + a["pow"] * .1 + a["mind"] * .2) * m["f"] + gear_bonus(p)
    ag, b = AGGRESSION[shot], m["b"]
    mt = 1 if _matches(shot, b["ln"]) else 0
    ph = m["phase"]
    risk = 1.1 if ph == "Powerplay" else 1.2 if ph == "Death overs" else 1.0
    bonus = .1 if ph in ("Powerplay", "Death overs") else 0
    wf = (m["wp"] / .05) ** 1.0
    om, vb = 1.0, 0.0                                           # unique skills: fewer dismissals, easier runs
    if ph == "Powerplay": om *= 1 - .05 * S("powerplay"); vb += .05 * S("powerplay")
    if ph == "Death overs": vb += .06 * S("death")
    k = "pace" if b["pace"] else "spin"
    om *= 1 - .04 * S(k); vb += .04 * S(k)
    if ph in ("Middle overs", "Session play"): om *= 1 - .05 * S("anchor")
    if m["label"] in ("Semi-final", "FINAL"): vb += .05 * S("bigmatch")
    if shot == 3: vb += .07 * S("heli")
    out_p = clamp((.025 + .09 * ag) * (1.7 - q - .2 * mt) * (b["st"] / (sk + 15)) * risk * wf * om, .003, .5)
    m["balls"] += 1
    m["pb"] += 1
    runs, out = 0, False
    if R() < out_p:
        out = True
    else:
        v = (R() * .7 + q * .8 + ag * .35 + mt * .2 + (sk - 50) / 160 + bonus + vb) * m["rf"] ** .5
        if shot == 0:
            runs = 1 if v > .9 else 0
        else:
            t0, t1, t2, t4 = RUN_T
            runs = 0 if v < t0 else 1 if v < t1 else 2 if v < t2 else 4 if v < t4 else (6 if shot >= 2 else 4)
    quality = "Perfectly timed" if q > .85 else "Mistimed" if q < .4 else "Decent contact"
    over = f"{(m['balls'] - 1) // 6}.{(m['balls'] - 1) % 6 + 1}"
    who = f"{b['who']}, " if b.get("who") else ""
    head = f"{over} {who}{b['sp']} km/h, {b['ln'].lower()}. {SHOTS[shot]}: " if b["pace"] else \
           f"{over} {who}spin, {b['ln'].lower()}. {SHOTS[shot]}: "
    if out:
        m["out"] = True
        m["wk"] += 1
        how = "bowled" if shot == 0 else "caught in the deep" if ag > .5 else "caught"
        m["log"].insert(0, f"W|{head}OUT, {how}.")
    else:
        m["pr"] += runs
        m["score"] += runs
        m["x4"] += runs == 4
        m["x6"] += runs == 6
        word = "dot ball" if runs == 0 else "FOUR" if runs == 4 else "SIX" if runs == 6 else f"{runs} run{'s' if runs > 1 else ''}"
        m["log"].insert(0, f"{'F' if runs >= 4 else 'N'}|{head}{quality}, {word}.")
    if m["mode"] == "limited" and not out and runs % 2 == 1 and m["balls"] < m["nb"]:   # partner faces the next ball
        r, w = _auto_ball(m["tf"], m["rf"], m["wp"])
        m["balls"] += 1
        m["score"] += r
        m["wk"] += w
    if m["mode"] == "innings":
        end = out or m["pb"] >= FORMATS[m["fmt"]]["cap"]
    else:
        end = out or m["balls"] >= m["nb"] or m["wk"] >= 10 or (m["target"] is not None and m["score"] >= m["target"])
    if end:
        finish(p, m)
    else:
        _next_ball(m)


def _result(m):
    """Work out W / L / D and fill in the rest of the match."""
    nb, tf, otf, rf, wp = m["nb"], m["tf"], m["otf"], m["rf"], m["wp"]
    if m["mode"] == "innings":
        base = nb * .9 * rf
        mine = base * tf * (INNINGS_BIAS + R() * .5) * 2 + m["pr"] * .5
        theirs = base * otf * (.75 + R() * .5) * 2
        m["score"], m["opp_score"], m["opp_w"] = round(mine), round(theirs), random.randint(4, 10)
        diff = mine - theirs
        thr = 25 + R() * 30
        return "W" if diff >= thr else "L" if diff <= -thr else "D"
    n = 0
    while m["target"] is None or m["score"] < m["target"]:       # finish our innings
        if m["balls"] >= nb or m["wk"] >= 10 or n > 400:
            break
        n += 1
        r, w = _auto_ball(tf, rf, wp)
        m["balls"] += 1; m["score"] += r; m["wk"] += w
    if m["target"] is not None:
        m["opp_w"] = random.randint(4, 10)
        return "W" if m["score"] >= m["target"] else "L"
    tot, b, w, sc = m["score"], 0, 0, 0                         # opponent chases our total
    while sc <= tot and b < nb and w < 10:
        r, k = _auto_ball(otf, rf, wp)
        b += 1; sc += r; w += k
    m["opp_score"], m["opp_w"] = sc, w
    return "W" if sc <= tot and not (sc == tot and R() < .5) else "L"


def _scorecard(p, m, wk):
    """Both sides' named players for the result screen (world stars and squad members)."""
    s, me = p["season"], f"{p['first']} {p['last']}"
    squad = lambda team, k: [n for n, r in s["riv"].items() if r["t"] == team and r["k"] == k]
    my_total = m["score"]
    opp_total = m["target"] - 1 if m["target"] is not None else (m["opp_score"] or 0)
    def bats(team, total, first=None):
        names, rest = squad(team, "b")[:2], max(0, total - (first[1] if first else 0))
        a, b = int(rest * random.uniform(.25, .4)), int(rest * random.uniform(.15, .3))
        out = ([first] if first else []) + [[names[0], a, ""], [names[1], b, ""]] if len(names) == 2 else ([first] if first else [])
        return out + [["Others and extras", max(0, rest - a - b), ""]] if len(names) == 2 else out
    def bowls(team, taken):
        names, out = squad(team, "w")[:2], []
        for i, n in enumerate(names):
            share = taken // 2 + (taken % 2 if i == 0 else 0)
            out.append([n, share])
        return out
    mine_bowl = bowls(s["my"], m["opp_w"] if m["opp_w"] is not None else random.randint(5, 10))
    if wk and ("bowler" in p["role"] or p["role"] == "All-rounder"):
        mine_bowl = [[me, wk]] + [[n, max(0, w - (1 if i == 0 else 0))] for i, (n, w) in enumerate(mine_bowl)]
    return {"my": {"team": s["my"], "total": my_total, "wk": m["wk"], "bat": bats(s["my"], my_total, [me, m["pr"], m["pb"]]),
                   "bowl": mine_bowl},
            "opp": {"team": m["opp"], "total": opp_total, "wk": m["opp_w"], "bat": bats(m["opp"], opp_total),
                    "bowl": bowls(m["opp"], m["wk"])}}


def finish(p, m):
    if m["done"]:
        return
    m["done"] = True
    res = _result(m)
    won = res == "W"
    F = FORMATS[m["fmt"]]
    pr, pb = m["pr"], m["pb"]
    sr = pr / pb * 100 if pb else 0
    wk = 0
    if "bowler" in p["role"] or p["role"] == "All-rounder":      # bowling is auto-simulated for now
        wk = int(R() * (1 + p["a"]["bow"] / 32) * (1.5 if F.get("multi") else 1) * (1 + .08 * sum(world.sk(p, x) for x in ("yorker", "swing", "mystery"))))
    if m["mode"] == "innings":
        rt = 4 + min(pr / 25, 3.3) + min(pb / 90, 1.2) + (.5 if won else 0) + wk * .6 - (.8 if m["out"] and pr == 0 else 0)
    else:
        rt = 4 + min(pr / (12 * m["nb"] / 120), 3.5) + clamp((sr - 100 * F["rf"]) / 60, -1, 1.5) + (.5 if won else 0) + wk * .7 - (1 if m["out"] and pr == 0 else 0)
    rt = round(clamp(rt, 3, 10), 1)
    ach = lambda t: t in p["ach"] or p["ach"].append(t)
    pom = won and rt >= 8
    old_hs = p["fst"][m["fmt"]]["hs"]
    for s in (p["st"], p["fst"][m["fmt"]]):
        s["m"] += 1; s["inn"] += 1; s["no"] += 0 if m["out"] else 1
        s["runs"] += pr; s["balls"] += pb; s["hs"] = max(s["hs"], pr)
        s["x4"] += m["x4"]; s["x6"] += m["x6"]; s["wk"] += wk
        s["won"] += won; s["lost"] += res == "L"; s["draw"] += res == "D"; s["pom"] += pom
        if 50 <= pr < 100: s["f50"] += 1
        if pr >= 100: s["f100"] += 1
    if 50 <= pr < 100: ach("First fifty")
    if pr >= 100: ach("First century")
    if pr >= 100 and m["fmt"] == "Test": ach("Test century")
    if won: ach("First win")
    if wk >= 3: ach("Three-wicket haul")
    if pom: ach("Player of the Match")
    rep_gain = round((rt - 5) * 4 + (3 if won else 1 if res == "D" else 0)) + (1 if p["captain"] and won else 0)
    D = world.diff(p)
    if rep_gain > 0:
        rep_gain = max(1, round(rep_gain * D["rep"]))
    p["rep"] = max(0, p["rep"] + rep_gain)
    p["xp"] += round(rt * 3)
    p["form"] = (p["form"] + [rt])[-5:]
    p["m"] += 1
    if rt >= 5.5:
        for k in ("bat", "tim", "pow", "mind"):
            p["a"][k] = min(99, p["a"][k] + R() * .5)
        if wk:
            p["a"]["bow"] = min(99, p["a"]["bow"] + R() * .6)
    promoted = ""
    nx = p["lv"] + 1
    if nx < len(LEVELS) and p["rep"] >= REP_NEEDED[nx] and ovr(p) >= OVR_NEEDED[nx] + D["req"] and (p.get("promo") or p["lv"]) < nx:
        p["promo"] = nx
        promoted = f"Selectors are impressed: you move up to {LEVELS[nx]} next season."
        p["log"].insert(0, promoted)
    fee = (p.get("ct") or {"fee": PAY[p["lv"]]})["fee"] * F["pay"] * (1.1 if p["captain"] else 1)
    earn = round(fee * (.6 + rt / 10 + (.25 if won else 0)) + m["x6"] * fee * .05 + (fee * 3 if pr >= 50 else 0) + wk * fee * .8 + (fee * 2 if pom else 0))
    gross = round(earn * D["pay"] + sum(sp["pm"] for sp in p["spons"]) * (1 + econ.sponsor_bonus(p)))
    inc = econ.pay_income(p, gross)                                 # tax and the agent's cut come off, debt is paid first
    earn = inc["net"]
    p["cash"] += earn
    worn = []
    for g in GEAR:
        k = p["gear"][g[0]]
        if k["left"] > 0:
            k["left"] -= 1
            if k["left"] == 0:
                worn.append(g[3][k["t"] - 1]); k["t"] = 0
    if p["hl"] > 0:
        p["hl"] -= 1
        if p["hl"] == 0:
            worn.append("your rented home"); p["home"] = 0
    if worn:
        p["log"].insert(0, "Worn out or expired: " + ", ".join(worn) + ". Buy again in the shop.")
    staff = world.pay_staff(p)
    if staff:
        p["log"].insert(0, staff)
    world.drift_rival(p, rt)
    p["ss"]["runs"] += pr; p["ss"]["wk"] += wk; p["ss"]["m"] += 1
    p["ss"]["x6"] = p["ss"].get("x6", 0) + m["x6"]; p["ss"]["f50"] = p["ss"].get("f50", 0) + (1 if pr >= 50 else 0)
    fol, inj = world.after_match(p, m, won, rt)
    word = {"W": "Won", "L": "Lost", "D": "Drew"}[res]
    p["log"].insert(0, f"Earned ₹{earn:,} from the match.")
    p["log"].insert(0, f"{word} vs {m['opp']} ({m['fmt']}). {pr}{'' if m['out'] else '*'} ({pb}), rating {rt}{f', {wk} wkt' if wk else ''}.")
    for a in world.check_achs(p, ovr(p)):
        m.setdefault("ach", []).append(a)
    del p["log"][30:]
    m["card"] = _scorecard(p, m, wk)
    m["res"] = {"won": won, "result": res, "pr": pr, "pb": pb, "rt": rt, "rg": rep_gain, "up": promoted, "wk": wk,
                "ern": earn, "gross": inc["gross"], "tax": inc["tax"], "agent": inc["agent"], "debt_paid": inc["debt_paid"], "fol": fol, "inj": inj, "pom": pom, "worn": worn, "ach": m.get("ach", []),
                "pbest": f"New highest score in {m['fmt']}: {pr}" if old_hs and pr > old_hs else ""}
    league.after_match(p, res)
    m["res"]["obj"] = p.pop("recent_obj", [])
