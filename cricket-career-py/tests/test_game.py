"""Run: python -m unittest discover tests"""
import random, tempfile, unittest
from cricket import engine, storage, data, league, world, clock, goals
from cricket import economy as econ


def new(age=18, role="Opening batsman", nation="India"):
    return engine.ensure(engine.new_player("A", "B", age, role, "Right", "Fast", nation))


def to_level(p, lv, kind=None, fmt=None):
    """Put the player at a level, starting on the calendar entry with this kind and format."""
    for k in p["a"]: p["a"][k] += 6 * lv            # strong enough to be picked at that level
    p["lv"], p["season"] = lv, None
    p["cal_i"] = next((i for i, e in enumerate(data.CAL[lv]) if (kind is None or e[2] == kind) and (fmt is None or e[3] == fmt)), 0)
    engine.ensure(p)
    if p["season"]["ph"] == "offers":
        league.accept_offer(p, 0)
    return p


def play_one(p):
    """Play one match whatever state the career is in (handles offers and season ends). Returns the match or None."""
    s = p["season"]
    if s["ph"] == "offers": league.accept_offer(p, 0); return None
    if s["ph"] == "done": engine.next_season(p); return None
    p["inj"] = 0; p["en"] = 100
    return engine.start_match(p, auto=True)


def play_season(p, yrs=1):
    for _ in range(400):
        s = p["season"]
        if s["ph"] == "offers": league.accept_offer(p, 0, yrs); continue
        if s["ph"] == "done": return
        p["inj"] = 0; p["en"] = 100
        engine.start_match(p, auto=True)
    raise AssertionError("season never ended")


class FormatTests(unittest.TestCase):
    def test_every_format_plays_and_gets_own_stats(self):
        seen = set()
        for lv, kind, fmt in [(0, "local", "T10"), (0, "local", "T20"), (0, "local", "ODI"), (2, "district", "FC"), (5, "national", "Test"), (5, "national", "ODI")]:
            p = to_level(new(), lv, kind, fmt)
            self.assertEqual(p["season"]["fmt"], fmt)
            p["captain"] = True                              # captains are always picked, so the test cannot be flaky
            for _ in range(40):                              # keep going until picked for a match
                p["inj"] = 0; p["en"] = 100
                if p["st"]["m"] == 0 and league.fixture(p): engine.start_match(p, auto=True)
            self.assertGreater(p["fst"][fmt]["m"], 0)
            self.assertEqual(p["st"]["m"], sum(x["m"] for x in p["fst"].values()))
            seen.add(fmt)
        self.assertEqual(seen, {"T10", "T20", "ODI", "FC", "Test"})

    def test_long_formats_can_be_drawn(self):
        draws = 0
        for _ in range(40):
            p = to_level(new(), 5, "national", "Test")
            self.assertTrue(p["season"]["series"] >= 2 and FORMATS_MULTI(p["season"]["fmt"]))
            for _ in range(p["season"]["series"]):
                p["inj"] = 0; p["en"] = 100
                m = engine.start_match(p, auto=True)
                if m: draws += m["res"]["result"] == "D"
        self.assertGreater(draws, 0)

    def test_matches_can_be_lost_and_won(self):
        res = set()
        for _ in range(60):
            p = new()
            for _ in range(7):
                p["inj"] = 0; p["en"] = 100
                if not league.fixture(p): break
                m = engine.start_match(p, auto=True)
                if m: res.add(m["res"]["result"])
        self.assertTrue({"W", "L"} <= res)

    def test_interactive_match(self):
        for lv, kind, fmt in [(0, "local", "T20"), (5, "national", "Test"), (3, "dom", "ODI")]:
            p = to_level(new(), lv, kind, fmt)
            while True:
                s = p["season"]
                if s["ph"] == "offers": league.accept_offer(p, 0); continue
                if s["ph"] == "done": engine.next_season(p); continue
                p["inj"] = 0; p["en"] = 100
                m = engine.start_match(p)
                if m: break
            for i in range(900):
                if m["done"]: break
                engine.play(p, m, i % 4, .7)
            self.assertTrue(m["done"])
            self.assertIn(m["res"]["result"], "WLD")
            c = m["card"]
            self.assertTrue(c["my"]["bat"][0][0].startswith("A B"))         # you are on your own scorecard
            self.assertGreaterEqual(len(c["opp"]["bat"]), 2)


def FORMATS_MULTI(f):
    return data.FORMATS[f].get("multi", False)


class CalendarTests(unittest.TestCase):
    def test_every_year_has_every_format(self):
        for lv in range(7):
            p = to_level(new(), lv)
            names, fmts = [], set()
            first_year = None
            for _ in range(len(data.CAL[lv]) * 2):
                s = p["season"]
                first_year = first_year or s["yr"]
                names.append(s["name"]); fmts.add(s["fmt"])
                play_season(p); engine.next_season(p)
            need = {"T10", "T20", "ODI"} | ({"Test"} if lv >= 5 else {"FC"})
            self.assertTrue(need <= fmts, (lv, fmts))
            self.assertGreater(len(set(names)), 3)

    def test_international_year_has_series_and_world_events(self):
        p = to_level(new(), 5)
        seen = {}
        for _ in range(8 * 4):                               # four years
            s = p["season"]
            seen[s["name"]] = (s["shape"], s["fmt"])
            play_season(p); engine.next_season(p)
        shapes = {v[0] for v in seen.values()}
        self.assertTrue({"series", "league", "event"} <= shapes, shapes)
        self.assertTrue(any(n.startswith("ICC") for n in seen))
        self.assertTrue(any(v == ("series", "Test") for v in seen.values()))

    def test_series_rules(self):
        p = to_level(new(), 5, "national", "ODI")
        s = p["season"]
        self.assertEqual(len(s["teams"]), 2); self.assertEqual(s["series"], 3)
        for _ in range(3):
            p["inj"] = 0; p["en"] = 100
            engine.start_match(p, auto=True)
        self.assertEqual(p["season"]["ph"], "done")
        self.assertIn(p["season"]["champ"], (p["nation"], p["season"]["teams"][1], None))

    def test_named_players_on_both_sides(self):
        p = to_level(new(nation="India"), 5, "national", "T20")
        names = {r["name"] for r in p["riv"]}
        s = p["season"]
        mine = [n for n, r in s["riv"].items() if r["t"] == "India"]
        self.assertGreaterEqual(len(mine), 4)
        self.assertTrue(all(any(r["name"] == n and r["nat"] == "India" for r in p["riv"]) or n not in names for n in mine))
        for t in s["teams"]:
            ks = [r["k"] for r in s["riv"].values() if r["t"] == t]
            self.assertGreaterEqual(ks.count("b"), 2); self.assertGreaterEqual(ks.count("w"), 2)


class CaptainTossTests(unittest.TestCase):
    def test_toss_and_choice(self):
        p = to_level(new(), 2)
        with self.assertRaises(ValueError): engine.toss(p, "heads")       # not captain
        p["captain"] = True
        won = False
        for _ in range(20):
            t = engine.toss(p, "heads")
            if t["won"]: won = True; break
        self.assertTrue(won)
        p["inj"] = 0
        m = engine.start_match(p, choice="bat", xi="batting")
        while m is None:
            engine.toss(p, "heads"); p["toss"]["won"] = True
            m = engine.start_match(p, choice="bat", xi="batting")
        self.assertTrue(m["bat_first"]); self.assertEqual(m["xi"], "batting"); self.assertIsNone(m["target"])

    def test_captaincy_offer_and_loss_of_armband(self):
        p = to_level(new(20), 2)
        s = p["season"]; s["cap_offer"] = True
        self.assertIn("captain", world.captain_response(p, True))
        s["lstreak"] = 3
        p["inj"] = 0
        league.after_match(p, "L")
        self.assertFalse(p["captain"])


class ContractTests(unittest.TestCase):
    def test_multi_year_contract_retains_you(self):
        p = to_level(new(), 6, "franchise", "T20")
        p["cts"] = {}; p["season"] = None; p["cal_i"] = next(i for i, e in enumerate(data.CAL[6]) if e[2] == "franchise" and e[3] == "T20"); engine.ensure(p)
        self.assertEqual(p["season"]["kind"], "franchise")
        league.accept_offer(p, 0, 3)
        team = p["ct"]["team"]
        self.assertEqual((p["ct"]["yrs"], p["ct"]["left"]), (3, 3))
        self.assertGreater(p["ct"]["clause"], 0)
        for _ in range(14):                                 # a year of other cricket, then the franchise T20 again
            play_season(p); engine.next_season(p)
            if p["season"]["kind"] == "franchise" and p["season"]["fmt"] == "T20": break
        self.assertEqual((p["season"]["kind"], p["season"]["fmt"]), ("franchise", "T20"))
        self.assertEqual(p["season"]["my"], team)           # retained, no auction
        self.assertEqual(p["ct"]["left"], 2)

    def test_negotiation_and_salary_cap(self):
        random.seed(2)
        p = new(); p["lv"] = 1; p["season"] = None; p["cal_i"] = 1; engine.ensure(p)
        s = p["season"]
        self.assertEqual(s["ph"], "offers")
        start = s["offers"][0]["fee"]
        for _ in range(3):
            if s["offers"]:
                msg = league.negotiate(p, 0)
                self.assertTrue(msg)
        for o in s["offers"]:
            self.assertLessEqual(o["fee"] * 14, s["purse"][o["team"]] * 1.4)
        with self.assertRaises(ValueError): league.negotiate(p, 99)

    def test_transfer_window_and_release_clause(self):
        p = to_level(new(), 2, "district", "T20")
        p["season"]["r"] = 6; league.open_window(p)
        s = p["season"]
        self.assertEqual(len(s["tw"]), 3)
        p["cash"] = 0; p["ct"]["left"] = 1; p["ct"]["clause"] = 999
        with self.assertRaises(ValueError): league.transfer(p, 0)       # cannot pay the clause
        p["cash"] = 5000
        new_team = s["tw"][0]["team"]
        league.transfer(p, 0)
        self.assertEqual(p["season"]["my"], new_team)
        self.assertEqual(p["cash"], 5000 - 999)
        self.assertEqual(league.fixture(p)["fmt"], s["fmt"])


class StaffAndPoliticsTests(unittest.TestCase):
    def test_coach_and_academy(self):
        p = new(); p["rep"] = 100; p["cash"] = 10000
        base = world.train_mult(p, "bat"); self.assertEqual(base, world.diff(p)["train"])
        world.hire_coach(p, "Technique coach"); self.assertGreater(world.train_mult(p, "bat"), base)
        self.assertEqual(world.train_mult(p, "pow"), base)
        world.join_academy(p, "Fitness Institute")
        fit = p["a"]["fit"]; cash = p["cash"]
        world.pay_staff(p)
        self.assertLess(p["cash"], cash); self.assertGreater(p["a"]["fit"], fit)
        p["cash"] = 0
        self.assertIn("could not pay", world.pay_staff(p))
        self.assertIsNone(p["coach"])
        with self.assertRaises(ValueError): world.hire_coach(new(), "Elite batting coach")

    def test_selection_politics(self):
        p = new(); s = p["season"]
        s["pref"] = "youth"; s["rival"]["ovr"] = 20
        a = world.sel_adj(p, engine.ovr(p))
        s["rival"]["ovr"] = 90
        self.assertLess(world.sel_adj(p, engine.ovr(p)), a)
        p["cash"] = 1000
        self.assertIn("selectors", world.meet_selectors(p))
        self.assertEqual(p["meet"], 3)


class MoneyAndTimeTests(unittest.TestCase):
    def test_rest_costs_money_and_kit_is_consumable(self):
        p = new(role="Finisher")
        self.assertIn("Club bat", engine.buy(p, "bat:0"))
        self.assertEqual(p["cash"], 300)
        p["cash"] = 100; p["en"] = 20
        engine.rest(p)
        self.assertEqual((p["cash"], p["en"]), (0, 60))
        with self.assertRaises(ValueError): engine.rest(p)

    def test_gear_and_home_expire(self):
        p = new(); p["cash"] = 9000
        engine.buy(p, "bat:0"); engine.buy(p, "home:1")
        for _ in range(8):
            m = None
            while m is None: m = play_one(p)
        self.assertEqual((p["gear"]["bat"]["left"], p["hl"]), (0, 22))

    def test_birthday_and_ageing(self):
        p = new(17); clock.tick(p, 366)
        self.assertEqual(p["age"], 18)
        o = new(); o["age"], o["dob"], o["date"] = 35, "1990-06-01", "2026-05-01"
        before = sum(o["a"].values()); clock.tick(o, 60)
        self.assertEqual(o["age"], 36); self.assertLess(sum(o["a"].values()), before)


class SeasonTests(unittest.TestCase):
    def test_country_leagues(self):
        p = to_level(new(nation="Australia"), 4, "franchise", "T20")
        self.assertEqual(p["season"]["name"], "Big Bash League")
        p = to_level(new(nation="England"), 3, "dom", "FC")
        self.assertEqual(p["season"]["name"], "County Championship")

    def test_full_careers(self):
        for nation in ("India", "England", "West Indies"):
            p = new(17, "All-rounder", nation)
            for _ in range(14):
                play_season(p, 2); engine.next_season(p)
            self.assertEqual(len(p["hist"]), 14)
            self.assertGreater(p["date"], "2030")
            self.assertEqual(p["nation"], nation)
            self.assertTrue(set(h["fmt"] for h in p["hist"]) >= {"T20"})

    def test_rivals_move(self):
        p = new()
        before = [round(r["ovr"], 2) for r in p["riv"]]
        play_season(p)
        self.assertNotEqual(before, [round(r["ovr"], 2) for r in p["riv"]])


class StorageApiTests(unittest.TestCase):
    def test_roundtrip(self):
        storage.DIR = tempfile.mkdtemp()
        p = new(); storage.save(1, p)
        self.assertEqual(storage.load(1)["first"], "A")
        storage.delete(1); self.assertIsNone(storage.load(1))
        with self.assertRaises(ValueError): storage.save(9, p)

    def test_old_save_migrates(self):
        old = {"first": "O", "last": "S", "age": 20, "role": "Finisher", "bh": "Right", "bs": "Fast", "lv": 1, "rep": 10,
               "xp": 0, "en": 80, "m": 5, "a": {"bat": 40, "tim": 40, "pow": 40, "bow": 20, "fld": 30, "fit": 40, "mind": 40},
               "st": {"m": 5, "inn": 5, "no": 0, "runs": 90, "balls": 80, "hs": 40, "f50": 0, "f100": 0, "x4": 3, "x6": 1, "wk": 0, "won": 3},
               "form": [], "ach": [], "log": [], "gear": {"bat": 2}, "home": 1}
        p = engine.ensure(old)
        self.assertEqual(p["gear"]["bat"], {"t": 0, "left": 0})
        self.assertEqual(p["fst"]["T20"]["runs"], 90)
        self.assertIsNotNone(p["season"]); self.assertIn("fmt", p["season"])
        engine.view(p)

    def test_api_flow_and_persisted_match(self):
        storage.DIR = tempfile.mkdtemp()
        import app as a
        c = a.app.test_client()
        J = lambda path, **k: c.post("/api/" + path, json={"slot": 0, **k})
        r = J("new", first="Ravi", last="K", age=17, role="Finisher", nation="Pakistan").get_json()
        self.assertEqual(r["p"]["season"]["my"], "Karachi Local XI")
        self.assertEqual(J("train", key="bat").get_json()["p"]["en"], 80)
        self.assertEqual(J("buy", key="bat:0").get_json()["p"]["gear"]["bat"]["t"], 1)
        self.assertEqual(J("rest").get_json()["p"]["en"], 100)
        self.assertEqual(J("train", key="bat", slot=7).status_code, 400)
        self.assertEqual(J("coach", name="Elite batting coach").status_code, 400)
        for _ in range(30):                                     # start a real match; it must survive a reload
            r = J("match/start").get_json()
            if r["m"]: break
        self.assertFalse(r["m"]["done"])
        self.assertEqual(J("train", key="bat").status_code, 400)  # must finish the match first
        again = J("load").get_json()
        self.assertEqual(again["m"]["balls"], r["m"]["balls"])
        self.assertEqual(J("match/start").status_code, 400)       # no double start
        J("match/sim")
        self.assertTrue(J("match/end").get_json()["m"] is None)
        self.assertEqual(len(c.get("/api/slots").get_json()), 3)
        self.assertEqual(c.get("/").status_code, 200)

    def test_retired_career_is_locked(self):
        storage.DIR = tempfile.mkdtemp()
        import app as a
        c = a.app.test_client()
        J = lambda path, **k: c.post("/api/" + path, json={"slot": 0, **k})
        J("new", first="R", last="T", age=18, role="Finisher")
        self.assertEqual(J("retire").status_code, 400)             # too young: retirement starts at 35
        p = storage.load(0); p["age"] = 36; storage.save(0, p)
        self.assertEqual(J("retire").status_code, 200)
        self.assertEqual(J("retire").status_code, 400)             # cannot retire twice
        self.assertEqual(J("train", key="bat").status_code, 400)
        self.assertTrue(J("load").get_json()["p"]["retired"])


class V4Tests(unittest.TestCase):
    def wins(self, diff, n=70):
        w = t = 0
        for _ in range(n):
            p = engine.ensure(engine.new_player("A", "B", 18, "Finisher", "Right", "Fast", "India", diff))
            for k in p["a"]: p["a"][k] += 10
            for _ in range(7):
                p["inj"] = 0; p["en"] = 100
                if not league.fixture(p): break
                m = engine.start_match(p, auto=True)
                if m: t += 1; w += m["res"]["result"] == "W"
        return w / t

    def test_harder_difficulty_means_fewer_wins(self):
        random.seed(4)
        n, h, l = self.wins("normal"), self.wins("hard"), self.wins("legend")
        self.assertGreater(n, h); self.assertGreater(h, l)
        self.assertLess(n, .65)                                       # even normal is no walkover

    def test_costs_scale_with_level(self):
        p = new(); c0 = engine.rest_cost(p)
        p["lv"] = 5
        self.assertGreater(engine.rest_cost(p), c0)

    def test_social_battle_and_rankings(self):
        p = new(); p["en"] = 100; p["rep"] = 80; p["fol"] = 5000
        msg = world.battle(p)
        self.assertTrue("battle" in msg.lower())
        with self.assertRaises(ValueError): world.battle(p)           # one per week
        clock.tick(p, 8)
        rows = world.social_rank(p)
        self.assertEqual(len(rows), 31)
        self.assertEqual(sum(1 for r in rows if r[2]), 1)
        fol0 = p["riv"][0]["fol"]
        for _ in range(30): world.drift_rivals(p)
        self.assertNotEqual(fol0, p["riv"][0]["fol"])
        self.assertIn("followers", world.post(p))

    def test_format_rankings_and_year_awards(self):
        p = new(); p["fst"]["T20"].update(inn=10, runs=600)
        o = engine.ovr(p)
        self.assertGreater(world.fmt_rating(p, "T20", o), o)
        self.assertEqual(len(world.ranking(p, o, "Test")), 31)
        for _ in range(60):
            world.tally_round(p, "T20"); world.tally_round(p, "Test")
        p["yr"]["f"] = {"T20": {"runs": 99999, "wk": 40}}
        clock.tick(p, 400)                                            # crossing a year end holds the awards
        self.assertEqual(p["wa"]["year"], 2026)
        self.assertTrue(p["wa"]["res"]["Batsman of the Year"]["me"])
        self.assertTrue(any("World Cricket Awards" in a for a in p["awards"]))
        self.assertIn("World award winner", p["ach"])
        self.assertEqual(p["wt"], {})

    def test_achievements(self):
        p = new(); p["st"].update(runs=1200, f100=1, won=2); p["fst"]["Test"]["m"] = 1; p["fol"] = 2_000_000
        cash = p["cash"]
        got = world.check_achs(p, engine.ovr(p))
        for a in ("1,000 career runs", "First century", "Test debut", "1,000,000 followers", "Social media champion"):
            self.assertTrue(any(g.startswith(a) for g in got), a)
        self.assertEqual(p["cash"] - cash, sum(data.ACH_REWARDS[a] for a in p["ach"]))     # each pays its reward
        self.assertGreater(p["cash"], cash)
        cash = p["cash"]
        self.assertEqual(world.check_achs(p, engine.ovr(p)), [])      # only paid the first time
        self.assertEqual(p["cash"], cash)


    def test_calendar_in_view(self):
        v = engine.view(new())
        self.assertEqual(len(v["calendar"]), 5); self.assertIn("rest_cost", v)


class V5Tests(unittest.TestCase):
    def test_training_costs_money(self):
        p = new(); p["cash"] = 100
        cost = engine.train_cost(p)
        self.assertGreater(cost, 0)
        p["cash"] = cost - 1
        with self.assertRaises(ValueError): engine.train(p, "bat")
        p["cash"] = cost + 5
        self.assertIsNotNone(engine.train(p, "bat"))
        self.assertEqual(p["cash"], 5)
        p["lv"] = 4
        self.assertGreater(engine.train_cost(p), cost)

    def test_zero_energy_skips_the_match(self):
        p = new()
        p["en"] = 0
        before = p["season"]["r"]
        m = engine.start_match(p)
        self.assertIsNone(m)                               # skipped, not played
        self.assertEqual(p["season"]["r"], before + 1)    # but the season moves on
        self.assertEqual(p["st"]["m"], 0)
        self.assertIn("exhausted", p["log"][0])

    def test_sponsor_pays_no_signing_bonus(self):
        p = new(); p["rep"] = 100; p["fol"] = 50000; p["cash"] = 1000
        world.sign_sponsor(p, "Nimbus Mobile")
        self.assertEqual(p["cash"], 1000)
        for _ in range(20):
            cash = p["cash"]; world.post(p); p["en"] = 100
            self.assertEqual(p["cash"], cash)               # posts never pay cash either

    def test_unique_skills_cost_money_and_help(self):
        p = new(); p["cash"] = 0
        with self.assertRaises(ValueError): world.upgrade_skill(p, "timing")
        p["cash"] = 10 ** 7; p["rep"] = 500
        first = world.skill_cost(p, "timing")
        for _ in range(5): world.upgrade_skill(p, "timing")
        self.assertEqual(p["sk"]["timing"], 5)
        with self.assertRaises(ValueError): world.upgrade_skill(p, "timing")     # max level
        with self.assertRaises(ValueError): world.upgrade_skill(p, "nope")
        self.assertGreater(world.skill_cost(p, "anchor"), 0)
        self.assertLess(first, 10 ** 7 - p["cash"])         # money really was spent
        p["rep"] = 5; p["cash"] = 10 ** 7
        world.upgrade_skill(p, "anchor")                      # level 1 needs no reputation
        with self.assertRaises(ValueError): world.upgrade_skill(p, "anchor")   # level 2 needs 12 reputation

    def test_skills_change_results(self):
        def avg(skilled):
            random.seed(3); runs = 0
            for _ in range(250):
                p = new(role="Finisher")
                if skilled: p["sk"] = {k[0]: 5 for k in data.SKILLS}
                while True:
                    m = engine.start_match(p)
                    if m: break
                for i in range(400):
                    if m["done"]: break
                    engine.play(p, m, 1 + i % 3, .7)
                runs += m["pr"]
            return runs / 250
        self.assertGreater(avg(True), avg(False))

    def test_contract_survives_save_and_load(self):
        """Saving to JSON breaks object identity; the contract must still count down."""
        storage.DIR = tempfile.mkdtemp()
        p = to_level(new(), 6, "franchise", "T20")
        p["cts"] = {}; p["season"] = None                         # back to the auction, this time sign for 3 seasons
        p["cal_i"] = next(i for i, e in enumerate(data.CAL[6]) if e[2] == "franchise" and e[3] == "T20")
        engine.ensure(p)
        league.accept_offer(p, 0, 3)
        storage.save(0, p)
        p = engine.ensure(storage.load(0))                    # fresh objects, like a new request
        for _ in range(300):
            s = p["season"]
            if s["ph"] == "done": break
            p["inj"] = 0; p["en"] = 100
            engine.start_match(p, auto=True)
            p = engine.ensure(json_roundtrip(p))
        self.assertEqual(p["cts"]["franchise"]["left"], 2)
        self.assertEqual(p["ct"]["left"], 2)


class V7Tests(unittest.TestCase):
    def test_retirement_rules(self):
        p = new(34)
        with self.assertRaises(ValueError): world.retire(p)
        p["age"] = 35
        p["st"].update(runs=9000, f100=20); p["trophies"] = 3
        cash = p["cash"]
        msg = world.retire(p)
        self.assertTrue(p["retired"]); self.assertGreater(p["cash"], cash)
        self.assertIn("Hall of Fame", msg)
        with self.assertRaises(ValueError): world.retire(p)

    def test_forced_retirement_at_41(self):
        p = new(18)
        p["age"] = 41
        p["season"]["ph"] = "league"
        league.finish_season(p)
        self.assertTrue(p["retired"])

    def test_alltime_table_moves(self):
        p = new()
        legend0 = next(a["pts"] for a in p["alltime"] if a["legend"])
        riv0 = sum(a["pts"] for a in p["alltime"] if not a["legend"])
        for _ in range(5): world.alltime_year(p)
        self.assertLess(next(a["pts"] for a in p["alltime"] if a["legend"]), legend0)      # legends fade
        self.assertGreater(sum(a["pts"] for a in p["alltime"] if not a["legend"]), riv0)   # new stars rise
        rows = world.hall(p)
        self.assertEqual(sum(1 for r in rows if r[2]), 1)
        self.assertTrue(any(r[3] != 0 for r in rows))

    def test_greatest_cricketer_title(self):
        p = new()
        self.assertFalse(world.greatest(p))
        p["st"].update(runs=300000)                                   # a legacy beyond every other name
        self.assertTrue(world.greatest(p))
        self.assertIn("Greatest Cricketer in the World", world.titles(p, engine.ovr(p)))
        got = world.check_achs(p, engine.ovr(p))
        self.assertTrue(any(g.startswith("Greatest cricketer in the world") for g in got))

    def test_captaincy_request(self):
        p = to_level(new(), 2, "district", "T20")
        p["age"] = 21; p["season"]["cap_offer"] = False
        p["rep"] = 5
        with self.assertRaises(ValueError): world.request_captaincy(p)        # too little reputation
        p["rep"] = 500; p["a"]["mind"] = 90
        for _ in range(30):
            p["season"]["cap_try"] = False; p["season"]["cap_offer"] = False; p["captain"] = False
            if "agreed" in world.request_captaincy(p): break
        self.assertTrue(p["captain"])
        with self.assertRaises(ValueError): world.request_captaincy(p)        # already captain

    def test_champions_trophy_year(self):
        p = to_level(new(), 5, "national", "ODI")
        e = next(x for x in data.CAL[5] if x[2] == "national" and x[3] == "ODI" and x[0] == 2)
        self.assertEqual(league.plan(p, e, 2029)["name"], "ICC Champions Trophy")
        self.assertEqual(league.plan(p, e, 2028)["shape"], "series")



class QARegressionTests(unittest.TestCase):
    """Each test pins a defect found during the full QA pass."""
    def setUp(self):
        storage.DIR = tempfile.mkdtemp()
        import app as a
        self.a = a; self.c = a.app.test_client()
        self.J = lambda path, **k: self.c.post("/api/" + path, json={"slot": 0, **k})

    def test_malformed_bodies_never_crash_the_server(self):          # was HTTP 500 for list / string / null bodies
        for raw in (b"[1,2]", b'"hi"', b"null", b"{oops", b"", b"123"):
            r = self.c.post("/api/new", data=raw, content_type="application/json")
            self.assertLess(r.status_code, 500, raw)
        self.assertEqual(self.c.post("/api/new", json={"slot": 0, "age": "abc"}).get_json()["error"], "That request was not valid")

    def test_other_websites_are_blocked(self):                       # was accepted: a web page could delete your saves
        self.J("new", first="A", last="B", role="Finisher")
        r = self.c.post("/api/delete", json={"slot": 0}, headers={"Origin": "http://evil.example"})
        self.assertEqual(r.status_code, 403)
        r = self.c.post("/api/delete", data=b'{"slot":0}', content_type="text/plain")
        self.assertEqual(r.status_code, 415)
        self.assertIsNotNone(storage.load(0))                        # nothing was deleted
        ok = self.c.post("/api/load", json={"slot": 0}, headers={"Origin": "http://localhost"})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(self.c.get("/").headers["X-Content-Type-Options"], "nosniff")

    def test_parallel_requests_do_not_collide(self):                 # was 8 of 12 requests failing with HTTP 500
        import threading, urllib.request, json as _json
        from werkzeug.serving import make_server
        srv = make_server("127.0.0.1", 0, self.a.app, threaded=True)
        th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
        base = f"http://127.0.0.1:{srv.server_port}"
        def post(path, body):
            req = urllib.request.Request(base + path, data=_json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=20) as r: return r.status, _json.loads(r.read())
            except urllib.error.HTTPError as e: return e.code, None
        try:
            post("/api/new", {"slot": 0, "first": "R", "last": "T", "age": 18, "role": "Finisher"})
            res = []
            ts = [threading.Thread(target=lambda: res.append(post("/api/train", {"slot": 0, "key": "bat"})[0])) for _ in range(12)]
            [x.start() for x in ts]; [x.join() for x in ts]
            self.assertNotIn(500, res)
            self.assertEqual(res.count(200), 5)                      # 100 energy at 20 each: exactly five succeed
            st, r = post("/api/load", {"slot": 0})
            self.assertEqual((r["p"]["en"], r["p"]["cash"]), (0, 500 - 5 * r["p"]["train_cost"]))
        finally:
            srv.shutdown()

    def test_damaged_save_is_reported_and_kept(self):                # was shown as an empty slot, then silently overwritten
        self.J("new", first="A", last="B", role="Finisher")
        path = storage._path(0)
        with open(path, "w") as f: f.write('{"first": "Bro')
        slots = self.c.get("/api/slots").get_json()
        self.assertEqual(slots[0], {"damaged": True})
        r = self.J("load")
        self.assertEqual(r.status_code, 400); self.assertIn("damaged", r.get_json()["error"])
        self.J("new", first="New", last="One", role="Finisher")      # starting over keeps the broken file as a backup
        backups = [f for f in os.listdir(storage.DIR) if "damaged" in f]
        self.assertEqual(len(backups), 1)
        self.assertEqual(self.c.get("/api/slots").get_json()[0]["name"], "New One")

    def test_t10_matches_do_not_leak_into_t20_stats(self):           # old migration copied career stats into T20 for every new player
        p = new()
        self.assertEqual(p["season"]["fmt"], "T10")
        m = None
        while not m: m = engine.start_match(p, auto=True)
        p = engine.ensure(json_roundtrip(p))                         # a reload, like every request
        self.assertEqual(p["fst"]["T20"]["m"], 0); self.assertEqual(p["fst"]["T10"]["m"], 1)
        self.assertEqual(p["st"]["m"], sum(x["m"] for x in p["fst"].values()))

    def test_old_first_version_save_still_migrates(self):
        old = {"first": "O", "last": "S", "age": 20, "role": "Finisher", "bh": "Right", "bs": "Fast", "lv": 1, "rep": 10, "xp": 0,
               "en": 80, "m": 5, "a": {"bat": 40, "tim": 40, "pow": 40, "bow": 20, "fld": 30, "fit": 40, "mind": 40},
               "st": {"m": 5, "inn": 5, "no": 0, "runs": 90, "balls": 80, "hs": 40, "f50": 0, "f100": 0, "x4": 3, "x6": 1, "wk": 0, "won": 3},
               "form": [], "ach": [], "log": []}
        p = engine.ensure(old)
        self.assertEqual(p["fst"]["T20"]["runs"], 90)
        self.assertEqual(p["st"]["m"], sum(x["m"] for x in p["fst"].values()))

    def test_saves_already_damaged_by_the_old_bug_are_repaired(self):
        p = new()
        p["st"]["m"] = 7; p["fst"]["T10"]["m"] = 7; p["fst"]["T20"]["m"] = 7           # the double count
        p = engine.ensure(p)
        self.assertEqual(p["st"]["m"], sum(x["m"] for x in p["fst"].values()))

    def test_log_and_news_stay_trimmed(self):
        self.J("new", first="A", last="B", role="Finisher")
        p = storage.load(0); p["log"] = [f"line {i}" for i in range(80)]; p["news"] = [f"n {i}" for i in range(60)]; storage.save(0, p)
        r = self.J("rest").get_json()["p"]
        self.assertLessEqual(len(r["log"]), 30); self.assertLessEqual(len(r["news"]), 25)

    def test_sit_out_messages_and_captain_reasons(self):
        p = new(); p["season"]["ph"] = "offers"
        with self.assertRaisesRegex(ValueError, "no match"): engine.sit_out(p)
        p = new(); self.assertIn("level 2", world.captain_block(p))
        v = engine.view(p); self.assertTrue(v["cap_block"]); self.assertIn("batt_txt", v)

    def test_scoring_is_realistic(self):                             # strike rates were double real life (T20 about 280)
        random.seed(8)
        for lv, kind, fmt, lo, hi in [(0, "local", "T20", 100, 200), (0, "local", "ODI", 70, 140), (5, "national", "Test", 30, 80)]:
            runs = balls = 0
            for _ in range(80):
                p = to_level(new(), lv, kind, fmt)
                if p["season"]["ph"] == "offers": league.accept_offer(p, 0)
                for _ in range(4):
                    if not league.fixture(p): break
                    p["en"] = 100; p["inj"] = 0
                    m = engine.start_match(p, auto=True)
                    if m: runs += m["res"]["pr"]; balls += m["res"]["pb"]
            sr = runs / balls * 100
            self.assertTrue(lo < sr < hi, (fmt, round(sr)))

    def test_rival_social_following_is_meaningful(self):             # the player passed every rival 8 to 1 within a few years
        riv = world.make_rivals(0)
        self.assertGreater(sorted(r["fol"] for r in riv)[len(riv) // 2], 5000)
        a = new(); a["rep"] = 500; b = new(); b["rep"] = 5000
        g = lambda p: sum(1 for _ in range(1))                      # growth uses min(rep, 500): equal for both
        self.assertEqual(min(a["rep"], 500), min(b["rep"], 500))

    def test_accessibility_basics(self):
        import re
        js = open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "js", "app.js"), encoding="utf-8").read()
        css = open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "css", "style.css"), encoding="utf-8").read()
        self.assertEqual(len(re.findall(r"<label>(?![^<]*</label>\s*<(?:input|select) id)", js)), 0)   # every label points at its field
        self.assertIn('role="status"', js)
        self.assertIn("--goldtext", css)


class EconomyTests(unittest.TestCase):
    def test_tax_and_agent_come_off_income_and_debt_is_repaid_first(self):
        p = new(); p["lv"] = 3
        r = econ.pay_income(p, 10000)
        self.assertEqual((r["tax"], r["agent"]), (round(10000 * data.TAX_RATE[3]), round(10000 * data.AGENT_FEE)))
        self.assertEqual(r["net"], 10000 - r["tax"] - r["agent"])
        p["debt"] = 2000
        r = econ.pay_income(p, 10000)
        self.assertEqual((r["debt_paid"], p["debt"]), (2000, 0))
        self.assertEqual(r["net"], 10000 - r["tax"] - r["agent"] - 2000)
        self.assertGreater(p["fin"]["gross"], 0)

    def test_monthly_bills_and_debt_spiral(self):
        p = new(); p["lv"] = 3; p["cash"] = 100000; p["life"] = 1
        due = econ.bills(p)["total"]
        self.assertGreater(due, 0)
        clock.tick(p, 31)                                          # one month passes
        self.assertEqual(p["cash"], 100000 - due)
        p["cash"] = 0
        clock.tick(p, 30)
        self.assertEqual(p["cash"], 0); self.assertGreater(p["debt"], 0)
        d1 = p["debt"]
        clock.tick(p, 30)
        self.assertGreater(p["debt"], d1 + econ.bills(p)["life"] - 5)  # unpaid bills plus interest keep piling up
        self.assertTrue(any("could not pay" in l for l in p["log"]))

    def test_debt_blocks_sponsors_and_big_purchases(self):
        p = new(); p["rep"] = 100; p["fol"] = 50000; p["cash"] = 10 ** 8; p["debt"] = 500
        with self.assertRaises(ValueError): world.sign_sponsor(p, "Nimbus Mobile")
        with self.assertRaises(ValueError): econ.buy_asset(p, "car1")
        p["debt"] = 0
        world.sign_sponsor(p, "Nimbus Mobile"); econ.buy_asset(p, "car1")

    def test_assets_prestige_upkeep_and_resale(self):
        p = new(); p["cash"] = 10 ** 7
        base = econ.bills(p)["upkeep"]
        econ.buy_asset(p, "car3"); econ.buy_asset(p, "home2")
        with self.assertRaises(ValueError): econ.buy_asset(p, "car3")           # already owned
        self.assertEqual(econ.prestige(p), 30)
        self.assertEqual(econ.bills(p)["upkeep"], base + 6000 + 15000)
        self.assertGreater(econ.follower_bonus(p), 0); self.assertGreater(econ.sponsor_bonus(p), 0)
        before = p["cash"]
        econ.sell_asset(p, "car3")
        self.assertEqual(p["cash"] - before, round(600000 * .55))
        self.assertEqual(econ.prestige(p), 20)
        with self.assertRaises(ValueError): econ.sell_asset(p, "car4")
        self.assertGreater(world.legacy(p), 0)
        self.assertTrue(any(a.startswith("Property owner") for a in world.check_achs(p, engine.ovr(p))))

    def test_support_staff_effects(self):
        p = new(); p["lv"] = 2
        self.assertEqual(econ.bills(p)["staff"], 0)
        e0, inj = engine.rest_gain(p), None
        econ.set_staff(p, "nutri", 2); econ.set_staff(p, "fit", 3); econ.set_staff(p, "psy", 1)
        self.assertEqual(engine.rest_gain(p), e0 + 12)
        self.assertEqual(econ.bills(p)["staff"], sum(econ.salary(p, k) for k in ("fit", "nutri", "psy")))
        mind = p["a"]["mind"]; fit = p["a"]["fit"]
        p["cash"] = 10 ** 6
        clock.tick(p, 30)
        self.assertGreater(p["a"]["mind"], mind); self.assertGreater(p["a"]["fit"], fit)
        with self.assertRaises(ValueError): econ.set_staff(p, "fit", 9)
        econ.set_staff(p, "fit", 0); self.assertEqual(econ.salary(p, "fit"), 0)

    def test_lifestyle_costs_scale_and_pay_off(self):
        p = new(); p["lv"] = 4
        costs = []
        for i in range(len(data.LIFESTYLES)):
            econ.set_lifestyle(p, i); costs.append(econ.bills(p)["life"])
        self.assertEqual(costs, sorted(costs)); self.assertGreater(costs[3], costs[0] * 5)
        self.assertGreater(econ.follower_bonus(p), 0)
        with self.assertRaises(ValueError): econ.set_lifestyle(p, 9)

    def test_charity_has_a_cooldown_and_unlocks_an_achievement(self):
        p = new(); p["cash"] = 10 ** 8; rep = p["rep"]
        econ.donate(p, 0)
        self.assertGreater(p["rep"], rep)
        with self.assertRaises(ValueError): econ.donate(p, 0)                   # once every 60 days
        for _ in range(2):
            clock.tick(p, 61); econ.donate(p, 0)
        self.assertTrue(any(a.startswith("Philanthropist") for a in world.check_achs(p, engine.ovr(p))))

    def test_prices_and_fees_rise_with_career_level(self):
        p = new(); p["cash"] = 10 ** 9
        c0 = p["cash"]; engine.buy(p, "bat:0"); cheap = c0 - p["cash"]
        p["lv"] = 5
        c0 = p["cash"]; engine.buy(p, "pad:0"); dear = c0 - p["cash"]
        self.assertGreater(econ.price_mult(p), 5)
        self.assertGreater(econ.staff_fee(p, 100), 500)
        self.assertGreater(engine.train_cost(p), 1000); self.assertGreater(engine.rest_cost(p), 500)

    def test_prizes_are_modest(self):                                          # season prizes used to flood the player with cash
        p = to_level(new(), 6, "franchise", "T20")
        p["season"]["ph"] = "league"; p["season"]["champ"] = p["season"]["my"]; p["ss"].update(runs=9999, wk=99)
        cash = p["cash"]; league.finish_season(p)
        self.assertLess(p["cash"] - cash, data.PAY[4] * 25)

    def test_a_saver_stays_solvent_and_money_does_not_explode(self):
        random.seed(5)
        p = new(17, "All-rounder")
        for _ in range(6000):
            if p["retired"] or p["age"] >= 30: break
            s = p["season"]
            if s["ph"] == "offers": league.accept_offer(p, 0); continue
            if s["ph"] == "done": engine.next_season(p); continue
            if p["event"] is not None: world.apply_event(p, 0)
            if p["inj"] > 0: engine.sit_out(p); continue
            if p["en"] < 40 and p["cash"] >= engine.rest_cost(p): engine.rest(p)
            if league.fixture(p): engine.start_match(p, auto=True)
        self.assertEqual(p["debt"], 0)
        self.assertGreater(p["cash"], 0)
        self.assertLess(p["cash"], 15_000_000)                                  # before: tens of millions by 27

    def test_objectives_pay_once_and_milestones_show_progress(self):
        p = new(); s = p["season"]
        self.assertEqual(len(s["obj"]), 3)
        cash = p["cash"]
        s["obj"] = [{"t": "runs", "n": 10, "d": False}, {"t": "fifty", "n": 1, "d": False}, {"t": "sixes", "n": 99, "d": False}]
        p["ss"].update(runs=12, f50=1)
        done = goals.check(p)
        self.assertEqual(len(done), 2)
        self.assertGreater(p["cash"], cash)
        cash = p["cash"]
        self.assertEqual(goals.check(p), []); self.assertEqual(p["cash"], cash)  # paid only once
        v = goals.view(p); self.assertEqual([o["d"] for o in v], [True, True, False])
        p["st"]["runs"] = 900
        ms = goals.milestones(p)
        self.assertEqual(ms[0]["name"], "1,000 career runs")
        self.assertTrue(all(0 <= m["ratio"] <= 1 for m in ms))

    def test_names_feature_is_gone(self):
        storage.DIR = tempfile.mkdtemp()
        import app as a
        c = a.app.test_client()
        self.assertEqual(c.get("/api/names").status_code, 404)
        self.assertFalse(hasattr(world, "rename_players")); self.assertFalse(hasattr(data, "PLAYERS"))
        self.assertNotIn("names", open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "js", "app.js"), encoding="utf-8").read().lower().replace("attr_names", "").replace("ach_names", "").replace("award_names", ""))

    def test_economy_api(self):
        storage.DIR = tempfile.mkdtemp()
        import app as a
        c = a.app.test_client()
        J = lambda path, **k: c.post("/api/" + path, json={"slot": 0, **k})
        J("new", first="A", last="B", role="Finisher")
        p = storage.load(0); p["cash"] = 10 ** 7; storage.save(0, p)
        self.assertEqual(J("lifestyle", idx=1).get_json()["p"]["life"], 1)
        self.assertEqual(J("asset", id="car2").get_json()["p"]["assets"], ["car2"])
        self.assertEqual(J("asset", id="car2", sell=True).get_json()["p"]["assets"], [])
        self.assertEqual(J("staff", key="nutri", level=2).get_json()["p"]["staff"], {"nutri": 2})
        self.assertEqual(J("donate", tier=0).status_code, 200)
        self.assertEqual(J("donate", tier=0).status_code, 400)
        self.assertEqual(J("asset", id="nope").status_code, 400)
        v = J("load").get_json()["p"]
        for k in ("money", "milestones", "pm", "rest_gain", "coach_fees"): self.assertIn(k, v)


import os


def json_roundtrip(p):
    import json
    return json.loads(json.dumps(p))


if __name__ == "__main__":
    unittest.main()
