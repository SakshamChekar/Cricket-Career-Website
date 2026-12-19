"""A real yearly calendar: leagues, bilateral series and world events in every format.
Contracts (multi-year, negotiation, transfers), selection politics and awards live here too."""
import datetime as dt
import math, random
from .data import *
from . import clock, goals, world

R = random.random
KIND_LV = {"local": 0, "club": 1, "district": 2, "franchise": 4}
LOCAL_NAMES = {"local": ("Local T10 Cup", "Local T20 League", "Local 50-Over Cup", "Local 2-Day League"),
               "club": ("Club T10 Blast", "Club League", "Club 50-Over Cup", "Club 2-Day League"),
               "district": ("District T10 Cup", "District Championship", "District 50-Over Cup", "District 3-Day Championship")}
FMT_IDX = {"T10": 0, "T20": 1, "ODI": 2, "FC": 3}


def calendar_entry(p):
    cal = CAL[p["lv"]]
    return cal[p["cal_i"] % len(cal)]


def _start(p, m, d):
    """When this calendar entry starts: on its date, or straight away if the previous competition overran it."""
    today = clock.D(p["date"])
    c = dt.date(today.year, m, d)
    if c >= today:
        return clock.iso(c)
    if (today - c).days <= 120:
        return p["date"]
    return clock.iso(dt.date(today.year + 1, m, d))


def _nearest(p):
    cal = CAL[p["lv"]]
    best = min(range(len(cal)), key=lambda i: clock.D(clock.next_on(p["date"], cal[i][0], cal[i][1])))
    return best


def _opp(p, year, m, d):
    others = [n for n in NATIONS if n != p["nation"]]
    return others[(year * 5 + m * 3 + d) % 7]


def plan(p, entry, year):
    """Name, shape and size of one calendar entry in a given year (world events replace some series)."""
    m, d, kind, fmt, shape, n = entry
    nd = NATION_DATA[p["nation"]]
    if kind in LOCAL_NAMES:
        return {"name": LOCAL_NAMES[kind][FMT_IDX[fmt]], "shape": "league", "n": 0, "opp": None}
    if kind == "dom":
        return {"name": nd["dom"].get(fmt, "State T10 Cup"), "shape": "league", "n": 0, "opp": None}
    if kind == "franchise":
        return {"name": nd["league"] if fmt == "T20" else "Pro T10 League", "shape": "league", "n": 0, "opp": None}
    if fmt == "T20" and m == 11 and year % 2 == 0:
        return {"name": "ICC T20 World Cup", "shape": "event", "n": 0, "opp": None}
    if fmt == "ODI" and m == 10 and year % 4 == 3:
        return {"name": "ICC Cricket World Cup", "shape": "event", "n": 0, "opp": None}
    if fmt == "ODI" and m == 2 and year % 4 == 1:
        return {"name": "ICC Champions Trophy", "shape": "event", "n": 0, "opp": None}
    opp = _opp(p, year, m, d)
    if fmt == "Test" and m == 8 and year % 2 == 1:
        return {"name": f"World Test Championship Final vs {opp}", "shape": "series", "n": 1, "opp": opp}
    return {"name": f"{fmt} Series vs {opp}", "shape": "series", "n": n, "opp": opp}


def team_list(p, kind, pl=None):
    nd = NATION_DATA[p["nation"]]
    if kind == "local": return [f"{c} Local XI" for c in nd["cities"]]
    if kind == "club": return [f"{c} Cricket Club" for c in nd["cities"]]
    if kind == "district": return [f"{c} District" for c in nd["cities"]]
    if kind == "dom": return list(nd["regions"])
    if kind == "franchise": return [f"{c} {n}" for c, n in zip(nd["cities"], NICKS)]
    if pl and pl["shape"] == "series":
        return [p["nation"], pl["opp"]]
    return [p["nation"]] + [n for n in NATIONS if n != p["nation"]][:7]


def _rounds(t, single):
    t, n, out = t[:], len(t), []
    for _ in range(n - 1):
        out.append([[t[i], t[n - 1 - i]] for i in range(n // 2)])
        t = [t[0]] + [t[-1]] + t[1:-1]
    return out if single else out + [[[b, a] for a, b in rd] for rd in out]


def _squads(p, kind, teams, lv):
    """Every team gets named players: the world's stars first (national sides use their own countrymen), then others."""
    pool = random.sample(p["riv"], len(p["riv"]))
    taken, riv, used = set(), {}, {r["name"] for r in p["riv"]}
    for t in teams:
        if kind == "national":
            stars = [r for r in pool if r.get("nat") == t and r["name"] not in taken][:4]
        else:
            stars = [r for r in pool if r["name"] not in taken][:4]
        members = []
        for r in stars:
            taken.add(r["name"])
            k = "b" if r["role"] == "b" else "w" if r["role"] == "w" else ("b" if len(members) % 2 == 0 else "w")
            members.append((r["name"], k, r["ovr"] * .85))
        for kk in ("b", "b", "w", "w"):                          # make sure there are two batters and two bowlers
            if sum(1 for _, x, _ in members if x == kk) < 2:
                while True:
                    nm = f"{random.choice(FIRST)} {random.choice(LAST)}"
                    if nm not in used and nm not in riv:
                        break
                members.append((nm, kk, 28 + lv * 3 + R() * 30))
        for nm, k, a in members:
            riv[nm] = {"t": t, "k": k, "a": a, "runs": 0, "wk": 0}
    return riv


def _contract(team, fee, sel, st, yrs=1, slot=None):
    return {"team": team, "fee": fee, "sel": sel, "str": st, "yrs": yrs, "left": yrs, "slot": slot,
            "clause": round(fee * 14 * yrs * .4)}


def new_season(p, ovr_value):
    first = p.get("season") is None
    if p.get("cal_i") is None:
        p["cal_i"] = _nearest(p)
    entry = calendar_entry(p)
    m, d, kind, fmt, _, _ = entry
    F = FORMATS[fmt]
    start = p["date"] if first else _start(p, m, d)
    if not first:
        gap = (clock.D(start) - clock.D(p["date"])).days
        if gap > 0:
            clock.tick(p, gap)
            if gap >= 20 and p["inj"] > 0:
                p["inj"] = 0
                p["log"].insert(0, "You recovered from your injury during the break.")
    p["cal_i"] += 1
    year = int(p["date"][:4])
    pl = plan(p, entry, year)
    lv = KIND_LV.get(kind, p["lv"])
    teams = team_list(p, kind, pl)
    base = 30 + lv * 8
    single = fmt != "T20" or pl["shape"] == "event"
    series = pl["shape"] == "series"
    s = {"yr": year, "lv": p["lv"], "lv_eff": lv, "kind": kind, "fmt": fmt, "name": pl["name"], "shape": pl["shape"],
         "start": start, "teams": teams, "my": None, "r": 0, "ph": "league", "po": None, "champ": None, "fin": False,
         "final_only": bool(F.get("multi")) and not series, "cap_try": False, "offers": [], "mine": [], "lead": None, "lstreak": 0, "tw": None,
         "str": {t: base + R() * 18 for t in teams}, "tab": {t: [0, 0, 0, 0] for t in teams},
         "rounds": [[[teams[0], teams[1]]] for _ in range(pl["n"])] if series else _rounds(teams, single),
         "series": pl["n"] if series else 0, "slot": SLOTS_OF.get(kind), "cap_offer": False}
    s["purse"] = {t: round(PAY[lv] * 14 * (1.6 + s["str"][t] / 80)) for t in teams}
    s["riv"] = _squads(p, kind, teams, lv)
    p["ss"] = {"runs": 0, "wk": 0, "m": 0, "x6": 0, "f50": 0}
    p["season"] = s
    p["captain"], p["toss"], p["meet"] = False, None, 0
    s["pref"] = random.choice(list(SEL_PREFS))
    s["rival"] = {"name": f"{random.choice(FIRST)} {random.choice(LAST)}", "ovr": ovr_value + random.randint(-6, 8)}
    slot = s["slot"]
    ct = p["cts"].get(slot) if slot else None
    main = fmt == "T20"
    if kind in ("local", "national"):
        s["my"] = teams[0]
        p["ct"] = _contract(teams[0], PAY[p["lv"] if kind == "national" else 0], 0, round(s["str"][teams[0]]))
    elif ct and ct["team"] in teams and (ct["left"] > 0 or not main):     # your deal runs on: no auction
        s["my"], p["ct"] = ct["team"], ct
        if main:
            p["log"].insert(0, f"Retained by {ct['team']}: {ct['left']} season(s) left on your contract.")
    else:
        s["ph"], p["ct"] = "offers", None
        boost = 1 + .4 * max(0, p["lv"] - 4) if kind == "franchise" else 1
        n = 2 + (p["rep"] > REP_NEEDED[p["lv"]] + 20) + (ovr_value > OVR_NEEDED[p["lv"]] + 8)
        cand = random.sample(teams, min(n, 8))
        if ct and ct["team"] in teams and ct["team"] not in cand:   # your old team makes a retention offer
            cand.insert(0, ct["team"])
        for t in cand:
            st = s["str"][t]
            fee = round(PAY[lv] * boost * (.7 + R() * .5 + st / 150))
            if ct and t == ct["team"]:
                fee = round(max(fee, ct["fee"] * 1.05))
            s["offers"].append({"team": t, "str": round(st), "fee": fee, "rounds": 0, "ret": bool(ct and t == ct["team"]),
                                "sel": round((55 + lv * 6 - st) / 200, 3)})
        s["offers"].sort(key=lambda o: -o["fee"])
    s["obj"] = goals.make(p, s)
    maybe_captain_offer(p, ovr_value)
    return s


def maybe_captain_offer(p, ovr_value):
    s = p["season"]
    if s["my"] and p["age"] >= 20 and p["lv"] >= 2 and p["rep"] >= REP_NEEDED[p["lv"]] + 25 \
            and ovr_value >= OVR_NEEDED[p["lv"]] + 6 and R() < .6:
        s["cap_offer"] = True


def accept_offer(p, idx, yrs=1):
    s = p["season"]
    if s["ph"] != "offers" or idx not in range(len(s["offers"])):
        raise ValueError("No such offer")
    if yrs not in (1, 2, 3):
        raise ValueError("Choose a contract of 1 to 3 seasons")
    o = s["offers"][idx]
    fee = round(o["fee"] * (1 + .06 * (yrs - 1)))
    ct = _contract(o["team"], fee, o["sel"], o["str"], yrs, s["slot"])
    s["my"], p["ct"], s["ph"] = o["team"], ct, "league"
    if s["slot"]:
        p["cts"][s["slot"]] = ct
    p["cash"] += fee * 2
    p["log"].insert(0, f"Signed with {o['team']} for {yrs} season(s). Signing bonus ₹{fee * 2:,}. Release clause ₹{ct['clause']:,}.")
    maybe_captain_offer(p, world_ovr(p))


def world_ovr(p):
    from .engine import ovr
    return ovr(p)


def negotiate(p, idx):
    """Ask for more money. Rivals may raise their bids, or a team may walk away. Teams have a salary cap."""
    s = p["season"]
    if s["ph"] != "offers" or idx not in range(len(s["offers"])):
        raise ValueError("No such offer")
    o = s["offers"][idx]
    if o["rounds"] >= 3:
        raise ValueError("They will not move any further")
    o["rounds"] += 1
    nego = world.sk(p, "negotiator")
    new = round(o["fee"] * (1.08 + R() * .12 + .01 * nego))
    out = []
    if len(s["offers"]) > 1 and R() < .35:
        other = random.choice([x for x in s["offers"] if x is not o])
        other["fee"] = round(other["fee"] * 1.1)
        out.append(f"Bidding war! {other['team']} raised their offer to ₹{other['fee']:,} per match.")
    if new * 14 > s["purse"][o["team"]]:
        return " ".join(out + [f"{o['team']} have hit their salary cap and cannot pay more."])
    if R() < (.12 + .1 * o["rounds"]) * (1 - .15 * nego) and len(s["offers"]) > 1:
        s["offers"].remove(o)
        return " ".join(out + [f"{o['team']} walked away from the deal."])
    o["fee"] = new
    return " ".join(out + [f"{o['team']} agreed to ₹{new:,} per match."])


def open_window(p):
    """Mid-season transfer window: other teams table offers (leagues only)."""
    s = p["season"]
    if s["tw"] is not None or s["kind"] in ("national", "local") or s["series"]:
        return
    lv = s["lv_eff"]
    others = [t for t in s["teams"] if t != s["my"]]
    s["tw"] = [{"team": t, "str": round(s["str"][t]), "fee": round(PAY[lv] * (.75 + R() * .5 + s["str"][t] / 150)),
                "sel": round((55 + lv * 6 - s["str"][t]) / 200, 3)} for t in random.sample(others, 3)]
    p["log"].insert(0, "The transfer window is open: other teams have made offers.")


def transfer(p, idx):
    s = p["season"]
    if not s["tw"] or idx not in range(len(s["tw"])):
        raise ValueError("The transfer window is closed")
    o, ct = s["tw"][idx], p["ct"]
    clause = ct["clause"] if ct and ct["left"] > 0 else 0
    if p["cash"] < clause:
        raise ValueError(f"You need ₹{clause:,} to pay your release clause")
    p["cash"] -= clause
    new = _contract(o["team"], o["fee"], o["sel"], o["str"], 1, s["slot"])
    if s["slot"]:
        p["cts"][s["slot"]] = new
    s["my"], p["ct"], s["tw"], s["lstreak"] = o["team"], new, [], 0
    p["captain"] = False
    p["log"].insert(0, f"Transferred to {o['team']}" + (f" after paying a ₹{clause:,} release clause." if clause else "."))


def pwin(s, a, b, hand=0):
    """Chance that a beats b. hand adds to b's strength (difficulty)."""
    return 1 / (1 + math.exp((s["str"][b] + hand - s["str"][a]) / 8))


def _draw_p(s, a, b):
    if not FORMATS[s["fmt"]].get("multi"):
        return 0
    return max(.08, .32 - abs(s["str"][a] - s["str"][b]) / 90)


def sim_game(s, a, b, hand=0):
    """Returns the winner, or None for a draw."""
    if R() < _draw_p(s, a, b):
        return None
    return a if R() < pwin(s, a, b, hand) else b


def fixture(p):
    s = p.get("season")
    if not s or not s["my"] or s["ph"] in ("offers", "done"):
        return None
    my = s["my"]
    if s["ph"] == "league":
        pairs = s["rounds"][s["r"]]
        label = f"Match {s['r'] + 1} of {s['series']}" if s["series"] else f"Round {s['r'] + 1} of {len(s['rounds'])}"
    elif s["ph"] == "semi":
        pairs, label = s["po"]["semi"], "Semi-final"
    else:
        pairs, label = [s["po"]["fin"]], "FINAL"
    for a, b in pairs:
        if my in (a, b):
            return {"opp": b if a == my else a, "label": label, "fmt": s["fmt"]}
    return None


def _record(s, a, b, w):
    multi = FORMATS[s["fmt"]].get("multi")
    for t in (a, b):
        s["tab"][t][0] += 1
    if w is None:                                     # draw
        s["tab"][a][3] += 2; s["tab"][b][3] += 2
        return
    l = b if w == a else a
    s["tab"][w][1] += 1; s["tab"][w][3] += 6 if multi else 2; s["tab"][l][2] += 1


def _sim_stats(s):
    F = FORMATS[s["fmt"]]
    k = (F["balls"] / 120) ** .8 * (1.5 if F.get("multi") else 1)
    for r in s["riv"].values():
        if r["k"] == "b":
            r["runs"] += int(R() ** 1.6 * r["a"] * 1.6 * k)
        else:
            r["wk"] += int(R() * (r["a"] / 22) * (1.8 if F.get("multi") else 1))


def _order(s):
    return sorted(s["teams"], key=lambda t: (-s["tab"][t][3], -s["tab"][t][1], -s["str"][t]))


def _playoffs(p):
    s = p["season"]
    top = _order(s)[:2 if s["final_only"] else 4]
    if s["my"] in top:
        s["q"] = True
    if s["final_only"]:
        s["po"] = {"semi": [], "fin": top}
        if s["my"] in top:
            s["ph"] = "final"
        else:
            s["champ"], s["ph"] = (sim_game(s, *top) or top[0]), "done"
        return
    s["po"] = {"semi": [[top[0], top[3]], [top[1], top[2]]], "fin": None}
    if s["my"] in top:
        s["ph"] = "semi"
        return
    w = [a if R() < pwin(s, a, b) else b for a, b in s["po"]["semi"]]
    s["champ"] = w[0] if R() < pwin(s, w[0], w[1]) else w[1]
    s["ph"] = "done"


def _end_series(s):
    a, b = s["teams"]
    wa, wb = s["tab"][a][1], s["tab"][b][1]
    s["champ"] = a if wa > wb else b if wb > wa else None
    s["ph"] = "done"


def after_match(p, res):
    """Call once the player's game is decided (played or skipped). res: 'W', 'L', 'D' (or True/False)."""
    res = res if res in ("W", "L", "D") else ("W" if res else "L")
    s, fx = p["season"], fixture(p)
    my, opp = s["my"], fx["opp"]
    seed = _order(s)
    s["mine"].append({"l": fx["label"], "opp": opp, "w": res})
    s["lstreak"] = s["lstreak"] + 1 if res == "L" else 0
    if p["captain"] and s["lstreak"] >= 4:
        p["captain"] = False
        p["log"].insert(0, "After four defeats in a row you lost the captaincy.")
    if s["ph"] == "league":
        for a, b in s["rounds"][s["r"]]:
            if my in (a, b):
                w = None if res == "D" else (my if res == "W" else opp)
            else:
                w = sim_game(s, a, b)
            _record(s, a, b, w)
        _sim_stats(s)
        world.drift_rivals(p)
        world.tally_round(p, s["fmt"])
        s["r"] += 1
        if not s["series"] and s["r"] in (len(s["rounds"]) // 2, len(s["rounds"]) // 2 + 1):
            open_window(p)
        if s["r"] > len(s["rounds"]) // 2 + 2:
            s["tw"] = []
        if s["r"] >= len(s["rounds"]):
            s["tw"] = []
            if s["series"]:
                _end_series(s)
            else:
                _playoffs(p)
    else:
        mine_wins = res == "W" or (res == "D" and seed.index(my) < seed.index(opp))   # a draw goes to the higher seed
        if s["ph"] == "semi":
            ws = []
            for a, b in s["po"]["semi"]:
                ws.append((my if mine_wins else opp) if my in (a, b) else (a if R() < pwin(s, a, b) else b))
            s["po"]["fin"] = ws
            if my in ws:
                s["ph"] = "final"
            else:
                s["champ"], s["ph"] = (ws[0] if R() < pwin(s, ws[0], ws[1]) else ws[1]), "done"
        else:
            s["champ"], s["ph"] = (my if mine_wins else opp), "done"
    clock.tick(p, 4)
    if s["ph"] == "done" and not s["fin"]:
        finish_season(p)
    p["recent_obj"] = goals.check(p)


def leaders(p, key, n=8):
    s = p["season"]
    rows = [[nm, r["t"], r[key], False] for nm, r in s["riv"].items() if (r["k"] == "b") == (key == "runs")]
    rows.append([f"{p['first']} {p['last']}", s["my"] or "-", p["ss"][key], True])
    return sorted(rows, key=lambda r: -r[2])[:n]


def finish_season(p):
    s, ss, lv = p["season"], p["ss"], p["season"]["lv_eff"]
    s["fin"] = True
    me = f"{p['first']} {p['last']}"
    brs = max((r["runs"] for r in s["riv"].values()), default=0)
    bwk = max((r["wk"] for r in s["riv"].values()), default=0)
    score = ss["runs"] + 25 * ss["wk"] + (30 if s["champ"] == s["my"] else 0)
    best = max((r["runs"] + 25 * r["wk"] for r in s["riv"].values()), default=0)
    got = []
    if ss["runs"] > brs and ss["runs"] > 0: got.append("Player of the Series (most runs)" if s["series"] else "Orange Cap (most runs)")
    if ss["wk"] > bwk and ss["wk"] > 0: got.append("Best Bowler of the Series" if s["series"] else "Purple Cap (most wickets)")
    if not s["series"] and score > best * .8 and score > 0: got.append("Player of the Tournament")
    if p["age"] <= 21 and score >= 150 * (1 + lv * .3): got.append("Emerging Player")
    for a in got:
        p["awards"].append(f"{s['yr']} {s['name']}: {a}")
        p["cash"] += PAY[lv] * 4
        p["news"].insert(0, f"{me} wins the {a}!")
    if s["champ"] == s["my"]:
        if s["series"]:
            p["rep"] += 10; p["cash"] += PAY[lv] * 3
            p["awards"].append(f"{s['yr']} {s['name']}: Series win")
            p["news"].insert(0, f"{s['my']} win the {s['name']}!")
        else:
            p["trophies"] += 1; p["rep"] += 20; p["cash"] += PAY[lv] * 8
            p["awards"].append(f"{s['yr']} {s['name']}: Champions with {s['my']}")
            p["news"].insert(0, f"{s['my']} are champions! {me} lifts the trophy.")
    order = _order(s)
    s["lead"] = {"runs": leaders(p, "runs"), "wk": leaders(p, "wk")}
    p["hist"].append({"yr": s["yr"], "name": s["name"], "fmt": s["fmt"], "team": s["my"],
                      "pos": order.index(s["my"]) + 1 if s["my"] in order else 0,
                      "champ": s["champ"], "runs": ss["runs"], "wk": ss["wk"], "aw": len(got)})
    ct = p["cts"].get(s["slot"]) if s["slot"] else None      # look up by slot: saving to JSON breaks object identity
    if ct and ct["team"] == s["my"] and s["fmt"] == "T20":    # a contract season passes with each main (T20) competition
        ct["left"] -= 1
        p["ct"] = ct
        if ct["left"] <= 0:
            p["log"].insert(0, f"Your contract with {ct['team']} has ended.")
    world.rivals_new_year(p)
    p["spons"] = []
    if p.get("promo"):
        p["lv"] = p["promo"]
        p["cal_i"] = _nearest(p)
        p["log"].insert(0, f"Promoted to {LEVELS[p['lv']]}!")
        p["ach"].append("Promoted to " + LEVELS[p["lv"]])
        p["promo"] = None
    if p["age"] >= FORCED_RETIRE_AGE and not p["retired"]:
        world.retire(p, force=True)
        p["log"].insert(0, f"At {p['age']} you retire from professional cricket.")
    res = "drawn" if s["champ"] is None else ("won" if s["champ"] == s["my"] else "lost")
    p["log"].insert(0, f"{s['name']} is over ({res}). " + (f"{len(got)} award{'s' if len(got) != 1 else ''}." if got else "No awards this time."))


def sview(p):
    s = p["season"]
    d = {k: s[k] for k in ("yr", "lv", "ph", "r", "my", "champ", "po", "mine", "lead", "name", "kind", "fmt", "start",
                           "tw", "pref", "rival", "cap_offer", "final_only", "shape", "series")}
    d["offers"] = [{**o, "space": s["purse"][o["team"]] - o["fee"] * 14} for o in s["offers"]]
    d["table"] = [[t] + s["tab"][t] for t in _order(s)]
    d["rounds_n"] = len(s["rounds"])
    d["start"] = clock.pretty(s["start"])
    d["obj"] = goals.view(p)
    return d


def upcoming(p, n=5):
    """The next competitions in your calendar, in date order (dates are approximate)."""
    cal = CAL[p["lv"]]
    cur = dict(p, date=p["date"])
    out, today = [], p["date"]
    for j in range(n):
        e = cal[(p["cal_i"] + j) % len(cal)]
        cur["date"] = today
        start = _start(cur, e[0], e[1])
        pl = plan(p, e, int(start[:4]))
        out.append({"name": pl["name"], "fmt": e[3], "date": clock.pretty(start), "shape": pl["shape"]})
        today = clock.iso(clock.D(start) + dt.timedelta(days=21))
    return out
