"""Season objectives (short goals with instant rewards) and milestones (long goals you can see closing in)."""
import math
import random
from .data import *

# type: (reward in match fees, reputation)
REWARDS = {"wins": (5, 2), "series": (8, 5), "runs": (5, 3), "wkts": (5, 3), "playoffs": (8, 4), "sixes": (3, 1), "fifty": (3, 1)}


def make(p, s):
    """Three objectives for this competition, scaled to its format, length and your role."""
    k = FORMATS[s["fmt"]]["balls"] / 120
    n_matches, lv = len(s["rounds"]), s["lv_eff"]
    bowler = "bowler" in p["role"] or p["role"] == "All-rounder"
    objs = []
    if s["series"]:
        objs.append({"t": "series", "n": 1})
    else:
        objs.append({"t": "wins", "n": max(2, round(n_matches * .45))})
    if bowler and random.random() < .6:
        objs.append({"t": "wkts", "n": max(3, round(n_matches * .5))})
    else:
        objs.append({"t": "runs", "n": max(20, round(28 * k ** .8 * n_matches * .6 * (.9 + lv * .04)))})
    third = ["fifty", "sixes"] + ([] if s["series"] else ["playoffs"])
    t = random.choice(third)
    objs.append({"t": t, "n": 1 if t in ("fifty", "playoffs") else max(2, round(n_matches * .35 * k))})
    for o in objs:
        o["d"] = False
    return objs


def progress(p, o):
    s, ss = p["season"], p["ss"]
    return {"runs": ss["runs"], "wkts": ss["wk"], "sixes": ss.get("x6", 0), "fifty": ss.get("f50", 0),
            "wins": s["tab"][s["my"]][1] if s["my"] else 0, "playoffs": 1 if s.get("q") else 0,
            "series": 1 if s["ph"] == "done" and s["champ"] == s["my"] else 0}[o["t"]]


def check(p):
    """Pay every objective that has just been met. Returns messages."""
    s, out = p["season"], []
    for o in s.get("obj", []):
        if not o["d"] and progress(p, o) >= o["n"]:
            o["d"] = True
            mult, rep = REWARDS[o["t"]]
            cash = round(PAY[s["lv_eff"]] * mult * DIFFICULTY.get(p.get("diff"), DIFFICULTY["normal"])["pay"])
            p["cash"] += cash
            p["rep"] += rep
            out.append(f"Objective complete: {label(o)} (+₹{cash:,}, +{rep} reputation)")
            p["log"].insert(0, out[-1])
    return out


def label(o):
    return {"runs": f"score {o['n']} runs", "wins": f"win {o['n']} matches", "sixes": f"hit {o['n']} sixes",
            "wkts": f"take {o['n']} wickets", "fifty": "score a fifty", "playoffs": "reach the playoffs",
            "series": "win the series"}[o["t"]]


def view(p):
    s = p["season"]
    return [{**o, "cur": min(progress(p, o), o["n"]), "label": label(o),
             "cash": round(PAY[s["lv_eff"]] * REWARDS[o["t"]][0]), "rep": REWARDS[o["t"]][1]} for o in s.get("obj", [])]


# ---------- milestones: the achievements you are closest to ----------
MILESTONES = [("1,000 career runs", lambda p: p["st"]["runs"], 1000), ("5,000 career runs", lambda p: p["st"]["runs"], 5000),
              ("10,000 career runs", lambda p: p["st"]["runs"], 10000), ("Five centuries", lambda p: p["st"]["f100"], 5),
              ("Ten Player of the Match awards", lambda p: p["st"]["pom"], 10), ("100 matches", lambda p: p["st"]["m"], 100),
              ("100,000 followers", lambda p: p["fol"], 100000), ("1,000,000 followers", lambda p: p["fol"], 1000000),
              ("Three titles", lambda p: p["trophies"], 3), ("Philanthropist", lambda p: p.get("don_n", 0), 3),
              ("Millionaire", lambda p: p["cash"], 1000000), ("First title", lambda p: p["trophies"], 1),
              ("First century", lambda p: p["st"]["f100"], 1), ("Debt free for a year", lambda p: p.get("debt_free", 0), 12)]


def milestones(p, n=4):
    rows = []
    for name, fn, target in MILESTONES:
        if name not in p["ach"]:
            cur = fn(p)
            rows.append({"name": name, "cur": min(cur, target), "target": target, "reward": ACH_REWARDS.get(name, 0),
                         "ratio": min(cur, target) / target})
    return sorted(rows, key=lambda r: -r["ratio"])[:n]
