"""Cricket Career: Flask server. Run: python app.py  then open http://127.0.0.1:5000"""
import json
import os
import threading
from urllib.parse import urlparse
from flask import Flask, g, jsonify, render_template, request
from cricket import data, economy, engine, league, storage, world

app = Flask(__name__)
LOCK = threading.RLock()     # one request at a time: this is a single-player game, and saves must never interleave


@app.before_request
def guard():
    """Block other websites from driving your local game, and serialise changes to the saves."""
    if request.method == "POST":
        origin = request.headers.get("Origin")
        if origin and urlparse(origin).netloc != request.host:
            return jsonify(ok=False, error="Blocked: this request came from another website"), 403
        if not request.is_json:
            return jsonify(ok=False, error="Requests must be JSON"), 415
        LOCK.acquire()
        g.locked = True


@app.teardown_request
def unlock(exc):
    if g.pop("locked", False):
        LOCK.release()


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                                               "font-src https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'none'")
    return resp


def body():
    b = request.get_json(force=True, silent=True)
    return b if isinstance(b, dict) else {}            # a list, string or null body is treated as empty


def slot_of(b):
    s = b.get("slot")
    if not isinstance(s, int) or isinstance(s, bool) or s not in range(storage.SLOTS):
        raise ValueError("bad slot")
    return s


def player(slot, allow_retired=False):
    p = storage.load(slot)
    if p is None:
        raise ValueError("no career in this slot")
    engine.ensure(p)
    if p["retired"] and not allow_retired:
        raise ValueError("This career has ended")
    return p


def reply(slot, p, **extra):
    del p["log"][30:]; del p["news"][25:]               # keep the saved game from growing forever
    storage.save(slot, p)                      # the match in progress is saved too, so a restart loses nothing
    return jsonify(ok=True, p=engine.view(p), m=p["cur"], **extra)


@app.errorhandler(ValueError)
def bad(e):
    msg = str(e)
    if msg.startswith(("invalid literal", "could not convert", "int()", "float()")):    # never show Python's own wording
        msg = "That request was not valid"
    return jsonify(ok=False, error=msg), 400


@app.errorhandler(KeyError)
@app.errorhandler(TypeError)
def bad_input(e):
    return jsonify(ok=False, error="That request was not valid"), 400


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/config")
def config():
    keys = ["LEVELS", "REP_NEEDED", "OVR_NEEDED", "ROLES", "SHOTS", "TRAINING", "ATTR_NAMES", "HOMES", "GEAR",
            "NATIONS", "SPONSORS", "HOME_MATCHES", "REST_COST", "FORMATS", "SEL_PREFS", "COACHES", "ACADEMIES", "DIFFICULTY", "ACH_NAMES", "AWARD_NAMES", "SKILLS", "SKILL_MAX", "TRAIN_COST", "ACH_REWARDS", "RETIRE_AGE", "FORCED_RETIRE_AGE", "LIFESTYLES", "ASSETS", "STAFF", "STAFF_MAX", "DONATIONS"]
    return jsonify({k: getattr(data, k) for k in keys})


@app.get("/api/slots")
def slots():
    out = []
    for i in range(storage.SLOTS):
        try:
            p = storage.load(i)
        except storage.Damaged:
            out.append({"damaged": True}); continue
        out.append(None if p is None else {"name": f"{p['first']} {p['last']}", "level": data.LEVELS[p["lv"]],
                                           "m": p["st"]["m"], "retired": p.get("retired", False)})
    return jsonify(out)


@app.post("/api/new")
def new():
    b = body(); s = slot_of(b)
    p = engine.new_player(str(b.get("first", "")).strip(), str(b.get("last", "")).strip(), int(b.get("age", 18)),
                          b.get("role", ""), b.get("bh", "Right"), b.get("bs", "Fast"), b.get("nation", "India"),
                          str(b.get("difficulty", "normal")))
    return reply(s, engine.ensure(p))


@app.post("/api/load")
def load():
    s = slot_of(body())
    return reply(s, player(s, allow_retired=True))


@app.post("/api/delete")
def delete():
    storage.delete(slot_of(body()))
    return jsonify(ok=True)


def simple(path):
    """Register a POST route that runs fn(p, body) and returns the new state."""
    def deco(fn):
        def route():
            b = body(); s = slot_of(b); p = player(s)
            if p["cur"] is not None and path not in ("event",):
                raise ValueError("Finish the match in progress first")
            return reply(s, p, msg=fn(p, b))
        route.__name__ = "r_" + path.replace("/", "_")
        app.post("/api/" + path)(route)
        return fn
    return deco


@simple("train")
def _train(p, b):
    gain = engine.train(p, b.get("key"))
    if gain is None:
        raise ValueError("Not enough energy or unknown skill")
    return f"{data.ATTR_NAMES[b['key']]} improved by {gain:.1f}."


@simple("rest")
def _rest(p, b):
    engine.rest(p)
    return f"Rested for ₹{data.REST_COST}."


@simple("buy")
def _buy(p, b):
    item = engine.buy(p, str(b.get("key")))
    if item is None:
        raise ValueError("Cannot buy that right now")
    return f"Bought: {item}."


@simple("offer")
def _offer(p, b):
    league.accept_offer(p, int(b.get("idx", -1)), int(b.get("yrs", 1)))
    return f"Contract signed with {p['ct']['team']} for {p['ct']['yrs']} season(s)."


@simple("negotiate")
def _negotiate(p, b):
    return league.negotiate(p, int(b.get("idx", -1)))


@simple("transfer")
def _transfer(p, b):
    league.transfer(p, int(b.get("idx", -1)))
    return f"You are now with {p['ct']['team']}."


@simple("captain")
def _captain(p, b):
    return world.captain_response(p, bool(b.get("accept")))


@simple("selectors")
def _selectors(p, b):
    return world.meet_selectors(p)


@simple("coach")
def _coach(p, b):
    if b.get("name") is None:
        p["coach"] = None
        return "You parted ways with your coach."
    return world.hire_coach(p, str(b["name"]))


@simple("academy")
def _academy(p, b):
    if b.get("name") is None:
        p["acad"] = None
        return "You left the academy."
    return world.join_academy(p, str(b["name"]))


@simple("season/next")
def _next(p, b):
    engine.next_season(p)
    return f"New competition: {p['season']['name']}."


@simple("event")
def _event(p, b):
    return world.apply_event(p, int(b.get("choice", -1)))


@simple("sponsor")
def _sponsor(p, b):
    return world.sign_sponsor(p, str(b.get("name")))


@simple("post")
def _post(p, b):
    return world.post(p)


@simple("skill")
def _skill(p, b):
    return world.upgrade_skill(p, str(b.get("id")))


@simple("lifestyle")
def _lifestyle(p, b):
    return economy.set_lifestyle(p, int(b.get("idx", -1)))


@simple("asset")
def _asset(p, b):
    return economy.sell_asset(p, str(b.get("id"))) if b.get("sell") else economy.buy_asset(p, str(b.get("id")))


@simple("staff")
def _staff(p, b):
    return economy.set_staff(p, str(b.get("key")), int(b.get("level", -1)))


@simple("donate")
def _donate(p, b):
    msg = economy.donate(p, int(b.get("tier", -1)))
    world.check_achs(p, engine.ovr(p))
    return msg


@simple("battle")
def _battle(p, b):
    msg = world.battle(p)
    world.check_achs(p, engine.ovr(p))
    return msg


@simple("physio")
def _physio(p, b):
    return world.physio(p)


@simple("sit")
def _sit(p, b):
    engine.sit_out(p)
    return "You sat out the round and the team played without you."


@simple("toss")
def _toss(p, b):
    t = engine.toss(p, str(b.get("call")))
    return f"It landed {t['coin']}. " + ("You won the toss: choose to bat or chase." if t["won"] else "You lost the toss; the opposition decide.")


@simple("retire")
def _retire(p, b):
    return engine.retire(p)


@simple("captain/ask")
def _captain_ask(p, b):
    return world.request_captaincy(p)


@app.post("/api/board")
def board():
    s = slot_of(body()); p = player(s, allow_retired=True); se = p["season"]
    o = engine.ovr(p)
    return jsonify(ok=True, runs=(se["lead"] or {}).get("runs") or league.leaders(p, "runs"),
                   wk=(se["lead"] or {}).get("wk") or league.leaders(p, "wk"),
                   rank=world.ranking(p, o), hall=world.hall(p)[:15], social=world.social_rank(p),
                   fmt_rank={f: world.ranking(p, o, f) for f in ("T20", "ODI", "Test")})


@app.post("/api/match/start")
def match_start():
    b = body(); s = slot_of(b); p = player(s)
    m = engine.start_match(p, bool(b.get("auto")), b.get("choice"), str(b.get("xi", "balanced")))
    if m is None:
        return reply(s, p, msg=p["log"][0])
    p["cur"] = m
    return reply(s, p)


def current(p):
    m = p["cur"]
    if not m or m["done"]:
        raise ValueError("No match in progress")
    return m


@app.post("/api/match/play")
def match_play():
    b = body(); s = slot_of(b); p = player(s); m = current(p)
    shot = int(b.get("shot", 1))
    if shot not in range(4):
        raise ValueError("bad shot")
    pos = engine.clamp(float(b.get("pos", .5)), 0, 1)
    engine.play(p, m, shot, engine.clamp(1 - abs(pos - .5) * 2.6, 0, 1))
    return reply(s, p)


@app.post("/api/match/sim")
def match_sim():
    s = slot_of(body()); p = player(s)
    engine.sim_rest(p, current(p))
    return reply(s, p)


@app.post("/api/match/end")
def match_end():
    s = slot_of(body()); p = player(s, allow_retired=True)
    if p["cur"] is not None and not p["cur"]["done"]:
        raise ValueError("The match is still in progress")
    p["cur"] = None
    return reply(s, p)


if __name__ == "__main__":
    # set CRICKET_DEBUG=1 to turn on Flask's debugger (only ever on your own computer)
    app.run(host="127.0.0.1", debug=os.environ.get("CRICKET_DEBUG") == "1")
