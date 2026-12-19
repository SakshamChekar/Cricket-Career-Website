"""Contracts (multi-year, retention, auction, transfers), captaincy, coaching and academies."""
import random
from .data import *

R = random.random
CONTRACT_KINDS = ("club", "district", "state", "franchise")


def cur(p):
    """The contract for the current competition (None while offers are still pending)."""
    s = p.get("season")
    if not s or s["ph"] == "offers":
        return None
    return p["cts"].get(s["kind"])


def _offers(p, s, ovr_value, exclude=None, n=None):
    lv = s["lv_eff"]
    boost = 1 + .4 * max(0, p["lv"] - 4) if s["kind"] == "franchise" else 1
    n = n or 2 + (p["rep"] > REP_NEEDED[p["lv"]] + 20) + (ovr_value > OVR_NEEDED[p["lv"]] + 8)
    pool = [t for t in s["teams"] if t != exclude]
    out = []
    for t in random.sample(pool, min(n, len(pool))):
        st = s["str"][t]
        fee = min(round(PAY[lv] * boost * (.7 + R() * .5 + st / 150)), int(s["purse"][t] / 14))
        out.append({"team": t, "str": round(st), "fee": fee, "sel": round((55 + lv * 6 - st) / 200, 3), "purse": round(s["purse"][t])})
    return sorted(out, key=lambda o: -o["fee"])


def setup(p, s, ovr_value):
    """Called when a contract-type competition starts: continue a multi-year deal, or open retention + auction."""
    kind = s["kind"]
    s["purse"] = {t: round(PAY[s["lv_eff"]] * 14 * 3 * (.7 + R() * .6)) for t in s["teams"]}
    s.update(push=0, retain=None, offers=[], tw_used=False, tw_offers=[])
    c = p["cts"].get(kind)
    if c and c["yrs_left"] > 0 and c["team"] in s["teams"]:
        c["yrs_left"] -= 1
        s["my"], s["ph"] = c["team"], "league"
        s["purse"][c["team"]] = max(0, s["purse"][c["team"]] - c["fee"] * 14)
        p["log"].insert(0, f"Contract with {c['team']} continues ({c['yrs_left']} more season(s) after this one).")
        return
    s["ph"] = "offers"
    if c and c["team"] in s["teams"]:             # your old team offers to retain you
        fee = round(c["fee"] * 1.03 * (1 + max(0, (ovr_value - OVR_NEEDED[p["lv"]]) / 300)))
        s["retain"] = {"team": c["team"], "fee": min(fee, int(s["purse"][c["team"]] / 14)), "str": round(s["str"][c["team"]]),
                       "sel": c.get("sel", 0), "purse": round(s["purse"][c["team"]])}
    s["offers"] = _offers(p, s, ovr_value, exclude=c["team"] if s["retain"] else None)


def sign(p, o, yrs):
    s = p["season"]
    if s["ph"] != "offers" or yrs not in TERM_MULT:
        raise ValueError("You cannot sign a contract right now")
    fee = round(o["fee"] * TERM_MULT[yrs])
    c = {"team": o["team"], "fee": fee, "sel": o["sel"], "str": o["str"], "yrs": yrs, "yrs_left": yrs - 1,
         "clause": round(fee * 14 * .6), "kind": s["kind"]}
    p["cts"][s["kind"]] = c
    s["my"], s["ph"], s["offers"], s["retain"] = o["team"], "league", [], None
    s["purse"][o["team"]] = max(0, s["purse"][o["team"]] - fee * 14)
    p["cash"] += fee * 2
    p["log"].insert(0, f"Signed a {yrs}-season deal with {o['team']} for ₹{fee:,} per match. Signing bonus ₹{fee * 2:,}.")
    return c


def accept(p, idx, yrs):
    s = p["season"]
    if idx not in range(len(s["offers"])):
        raise ValueError("No such offer")
    return sign(p, s["offers"][idx], yrs)


def retain(p, yrs):
    s = p["season"]
    if not s.get("retain"):
        raise ValueError("No retention offer")
    return sign(p, s["retain"], yrs)


def release_into_auction(p):
    s = p["season"]
    if not s.get("retain"):
        raise ValueError("Nothing to release")
    s["retain"] = None
    p["log"].insert(0, "You chose to enter the auction.")


def push_bidding(p):
    """Bidding war: teams raise their bids, limited by their purse (salary cap). Some may drop out."""
    s = p["season"]
    if s["ph"] != "offers" or s["kind"] != "franchise" or s["push"] >= 3 or not s["offers"]:
        raise ValueError("No bidding war possible right now")
    s["push"] += 1
    kept, dropped = [], []
    for o in s["offers"]:
        if len(s["offers"]) - len(dropped) > 1 and R() < .2:
            dropped.append(o["team"]); continue
        cap = int(s["purse"][o["team"]] / 14)
        o["fee"] = min(cap, round(o["fee"] * (1.04 + R() * .14)))
        kept.append(o)
    s["offers"] = sorted(kept, key=lambda o: -o["fee"])
    return "Bidding war! Bids went up." + (f" {', '.join(dropped)} dropped out." if dropped else "")


def terminate(p):
    c = cur(p)
    if not c or c["yrs_left"] <= 0:
        raise ValueError("Only multi-year deals can be ended early")
    cost = round(c["clause"] * .5)
    if p["cash"] < cost:
        raise ValueError(f"Releasing yourself costs ₹{cost:,}")
    p["cash"] -= cost
    c["yrs_left"] = 0
    p["log"].insert(0, f"You paid ₹{cost:,} to end your contract early. You become a free agent next season.")
    return cost


def open_transfers(p, ovr_value):
    s = p["season"]
    c = cur(p)
    if s["ph"] != "league" or s["kind"] not in CONTRACT_KINDS or not c or s["tw_used"] or not 5 <= s["r"] <= 9:
        raise ValueError("The transfer window is closed (open mid-season, once per season)")
    s["tw_offers"] = _offers(p, s, ovr_value, exclude=s["my"], n=3)


def take_transfer(p, idx):
    s, c = p["season"], cur(p)
    if not s.get("tw_offers") or idx not in range(len(s["tw_offers"])) or not c:
        raise ValueError("No such transfer")
    if p["cash"] < c["clause"]:
        raise ValueError(f"Your release clause is ₹{c['clause']:,}")
    o = s["tw_offers"][idx]
    p["cash"] -= c["clause"]
    fee = o["fee"]
    p["cts"][s["kind"]] = {"team": o["team"], "fee": fee, "sel": o["sel"], "str": o["str"], "yrs": 1, "yrs_left": 0,
                           "clause": round(fee * 14 * .6), "kind": s["kind"]}
    s["purse"][o["team"]] = max(0, s["purse"][o["team"]] - fee * 14)
    p["log"].insert(0, f"Transferred from {s['my']} to {o['team']} (release clause ₹{c['clause']:,}).")
    p["news"].insert(0, f"{p['first']} {p['last']} moves to {o['team']} mid-season.")
    s["my"], s["tw_used"], s["tw_offers"] = o["team"], True, []
    p["capt"] = None


# ---------- captaincy ----------
def check_captain(p, avg_form):
    s = p["season"]
    if p.get("capt") or p.get("capt_offer") or s["kind"] == "local" or s["ph"] != "league":
        return
    if p["rep"] >= REP_NEEDED[p["lv"]] + 35 and avg_form >= 6 and R() < .3:
        p["capt_offer"] = True
        p["log"].insert(0, f"{s['my']} offer you the captaincy!")


def answer_captain(p, yes):
    if not p.get("capt_offer"):
        raise ValueError("No offer")
    p["capt_offer"] = False
    if yes:
        p["capt"] = {"team": p["season"]["my"], "loss": 0}
        p["log"].insert(0, f"You are now captain of {p['season']['my']}.")
        p["news"].insert(0, f"{p['first']} {p['last']} named captain of {p['season']['my']}.")


def captain_result(p, res):
    c = p.get("capt")
    if not c:
        return
    if res == "W":
        c["loss"] = 0; p["rep"] += 1
    elif res == "L":
        c["loss"] += 1
        if c["loss"] >= 4:
            p["capt"] = None
            p["log"].insert(0, "Four defeats in a row: you were removed as captain.")


def season_start(p):
    s = p["season"]
    p["capt_offer"] = False
    if p.get("capt") and p["capt"]["team"] != s["my"] and s["ph"] != "offers":
        p["capt"] = None


# ---------- coaching and academies ----------
def hire_coach(p, skill, tier):
    if skill not in p["a"] or tier not in range(len(COACH_TIERS)):
        raise ValueError("Unknown coach")
    c = COACH_TIERS[tier]
    if p["cash"] < c[1]:
        raise ValueError("Not enough cash")
    p["cash"] -= c[1]
    p["coach"] = {"skill": skill, "tier": tier, "left": c[3]}
    return f"{c[0]} hired for {ATTR_NAMES[skill]} ({c[3]} matches)."


def join_academy(p, idx):
    if idx not in range(len(ACADEMIES)):
        raise ValueError("Unknown academy")
    a = ACADEMIES[idx]
    if p["age"] > 22:
        raise ValueError("Academies take players aged 22 or under")
    if p["rep"] < a[2] or p["cash"] < a[1]:
        raise ValueError(f"Needs reputation {a[2]} and ₹{a[1]:,}")
    p["cash"] -= a[1]
    p["acad"] = {"idx": idx, "left": a[3]}
    return f"Joined the {a[0]} for {a[3]} matches."


def train_mult(p, key):
    m = 1.0
    c = p.get("coach")
    if c and c["left"] > 0 and c["skill"] == key:
        m += COACH_TIERS[c["tier"]][2]
    a = p.get("acad")
    if a and a["left"] > 0:
        m += ACADEMIES[a["idx"]][4]
    return m


def per_match(p):
    """Coaching works a little every match played, then runs out."""
    ended = []
    c = p.get("coach")
    if c and c["left"] > 0:
        p["a"][c["skill"]] = min(99, p["a"][c["skill"]] + COACH_TIERS[c["tier"]][2] * .25)
        c["left"] -= 1
        if c["left"] == 0:
            ended.append(COACH_TIERS[c["tier"]][0]); p["coach"] = None
    a = p.get("acad")
    if a and a["left"] > 0:
        for k in p["a"]:
            p["a"][k] = min(99, p["a"][k] + .05)
        a["left"] -= 1
        if a["left"] == 0:
            ended.append(ACADEMIES[a["idx"]][0]); p["acad"] = None
    return ended
