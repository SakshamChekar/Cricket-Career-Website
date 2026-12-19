"""Static game data: levels, teams, shop items."""
LEVELS = ["Local Cricket", "Club Cricket", "District Cricket", "State Cricket",
          "Domestic Pro", "International", "Cricket Legend"]
TEAMS = ["Lakeside Local XI", "Riverside Club", "District Falcons", "State Titans",
         "Metro Strikers", "National Team", "World XI"]
COMPS = ["Local T20 League", "Club League", "District Championship", "State T20 Cup",
         "National T20 League", "International T20 Series", "World Cup"]
REP_NEEDED = [0, 30, 80, 160, 280, 450, 700]      # reputation to enter each level
OVR_NEEDED = [0, 28, 36, 45, 54, 63, 72]          # overall rating to enter each level
ROLES = ["Opening batsman", "Middle-order batsman", "Finisher", "All-rounder",
         "Fast bowler", "Spin bowler", "Wicketkeeper"]
ENTRY_BALL = {"Opening batsman": 0, "Middle-order batsman": 30, "Finisher": 66,
              "All-rounder": 24, "Fast bowler": 84, "Spin bowler": 84, "Wicketkeeper": 30}
SHOTS = ["Defend", "Drive", "Pull / Cut", "Loft"]
AGGRESSION = [0, .45, .6, 1]
TRAINING = [["Batting practice", "bat"], ["Timing nets", "tim"], ["Power hitting", "pow"],
            ["Bowling practice", "bow"], ["Fielding drills", "fld"], ["Fitness", "fit"],
            ["Mental preparation", "mind"]]
ATTR_NAMES = {"bat": "Technique", "tim": "Timing", "pow": "Power", "bow": "Bowling",
              "fld": "Fielding", "fit": "Fitness", "mind": "Temperament"}
PAY = [70, 170, 350, 850, 2600, 8200, 20000]       # base match pay per level
# name, price, extra energy when resting
HOMES = [["Shared room", 0, 0], ["Rented flat", 600, 8], ["Apartment", 3000, 15],
         ["Family house", 12000, 25], ["Villa", 45000, 35]]   # leases: price covers HOME_USES matches
# key, label, [(price, skill bonus)] per tier, tier names
# Gear is a consumable: each purchase works for a number of MATCHES PLAYED, then you buy again.
# tiers are [price, skill bonus, matches it lasts]
GEAR = [["bat", "Bat", [[200, .5, 8], [1200, 1.2, 12], [6000, 2.2, 16]], ["Club bat", "Pro bat", "Elite bat"]],
        ["pad", "Pads and gloves", [[150, .4, 8], [900, 1, 12], [4500, 1.8, 16]], ["Basic pads", "Match pads", "Pro kit"]],
        ["shoe", "Shoes", [[120, .3, 8], [700, .8, 12], [3500, 1.4, 16]], ["Spikes", "Light spikes", "Pro spikes"]],
        ["helm", "Helmet", [[100, .3, 8], [600, .7, 12], [3000, 1.2, 16]], ["Standard helmet", "Carbon helmet", "Elite helmet"]]]
HOME_MATCHES = 30      # a rented home lasts this many matches played
REST_COST = 100        # energy is not free: one rest costs this much

# ---------- v2: leagues, internet life, events ----------
# Franchise names are original (city + nickname). Edit freely to use any names you like.
NATIONS = ["India", "Australia", "England", "South Africa", "New Zealand", "Pakistan", "Sri Lanka", "West Indies"]
# Real countries, cities, regions and tournament names. Franchise nicknames are original (real club names are trademarks).
NICKS = ["Mariners", "Chargers", "Bulls", "Kestrels", "Dynamos", "Hawks", "Panthers", "Gladiators"]
NATION_DATA = {
    "India": {"dom": {'T20': 'Syed Mushtaq Ali Trophy', 'ODI': 'Vijay Hazare Trophy', 'FC': 'Ranji Trophy'}, "regions": ["Maharashtra", "Karnataka", "Tamil Nadu", "Delhi", "Punjab", "Gujarat", "Bengal", "Rajasthan"],
              "cities": ["Mumbai", "Chennai", "Bengaluru", "Kolkata", "Delhi", "Hyderabad", "Jaipur", "Lucknow"],
              "league": "Indian Premier League", "domestic": "Ranji Trophy"},
    "Australia": {"dom": {'T20': 'Australian Domestic T20', 'ODI': 'Marsh One-Day Cup', 'FC': 'Sheffield Shield'}, "regions": ["New South Wales", "Victoria", "Queensland", "South Australia", "Western Australia", "Tasmania", "ACT", "Northern Territory"],
                  "cities": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide", "Hobart", "Canberra", "Geelong"],
                  "league": "Big Bash League", "domestic": "Sheffield Shield"},
    "England": {"dom": {'T20': 'T20 Blast', 'ODI': 'One-Day Cup', 'FC': 'County Championship'}, "regions": ["Yorkshire", "Lancashire", "Surrey", "Essex", "Kent", "Sussex", "Warwickshire", "Hampshire"],
                "cities": ["London", "Manchester", "Birmingham", "Leeds", "Southampton", "Nottingham", "Cardiff", "Bristol"],
                "league": "T20 Blast", "domestic": "County Championship"},
    "South Africa": {"dom": {'T20': 'CSA T20 Challenge', 'ODI': 'CSA One-Day Cup', 'FC': 'CSA 4-Day Series'}, "regions": ["Gauteng", "Western Province", "KwaZulu-Natal", "Eastern Cape", "Free State", "Northerns", "Boland", "North West"],
                     "cities": ["Johannesburg", "Cape Town", "Durban", "Pretoria", "Gqeberha", "Paarl", "Bloemfontein", "Centurion"],
                     "league": "SA20", "domestic": "CSA 4-Day Series"},
    "New Zealand": {"dom": {'T20': 'Super Smash', 'ODI': 'Ford Trophy', 'FC': 'Plunket Shield'}, "regions": ["Auckland", "Wellington", "Canterbury", "Otago", "Northern Districts", "Central Districts", "Hawke's Bay", "Southland"],
                    "cities": ["Auckland", "Wellington", "Christchurch", "Dunedin", "Hamilton", "Napier", "Nelson", "Queenstown"],
                    "league": "Super Smash", "domestic": "Plunket Shield"},
    "Pakistan": {"dom": {'T20': 'National T20 Cup', 'ODI': 'Champions One-Day Cup', 'FC': 'Quaid-e-Azam Trophy'}, "regions": ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad", "Karachi", "Lahore", "Peshawar"],
                 "cities": ["Karachi", "Lahore", "Islamabad", "Peshawar", "Multan", "Quetta", "Rawalpindi", "Faisalabad"],
                 "league": "Pakistan Super League", "domestic": "Quaid-e-Azam Trophy"},
    "Sri Lanka": {"dom": {'T20': 'SLC T20 League', 'ODI': 'Major Limited Overs Tournament', 'FC': 'Premier League Tournament'}, "regions": ["Colombo", "Kandy", "Galle", "Jaffna", "Dambulla", "Matara", "Negombo", "Kurunegala"],
                  "cities": ["Colombo", "Kandy", "Galle", "Jaffna", "Dambulla", "Matara", "Negombo", "Kurunegala"],
                  "league": "Lanka Premier League", "domestic": "Premier League Tournament"},
    "West Indies": {"dom": {'T20': 'Regional T20 Blast', 'ODI': 'Super50 Cup', 'FC': 'Four-Day Championship'}, "regions": ["Jamaica", "Barbados", "Trinidad and Tobago", "Guyana", "Leeward Islands", "Windward Islands", "Antigua", "St Lucia"],
                    "cities": ["Kingston", "Bridgetown", "Port of Spain", "Georgetown", "Basseterre", "Castries", "St John's", "St George's"],
                    "league": "Caribbean Premier League", "domestic": "Regional Super50"},
}
START_MD = {"local": (1, 15), "club": (2, 1), "district": (8, 1), "state": (10, 1), "franchise": (3, 25), "national": (6, 1)}
# name, min reputation, (no signing money any more), money per match
SPONSORS = [["Nimbus Mobile", 20, 0, 20], ["Apex Energy", 60, 0, 70], ["Kinetic Gear", 120, 0, 210],
            ["Crown Motors", 250, 0, 875], ["Orbit Telecom", 450, 0, 3150], ["Meridian Airways", 650, 0, 10500]]
EVENTS = [
    {"t": "A reporter asks for a post-match interview.", "c": [
        ["Be confident", {"fol": 120, "rep": 3}, "Fans loved the swagger. +followers, +reputation."],
        ["Stay humble", {"mind": 1, "rep": 2}, "A calm, respectful answer. +temperament."],
        ["Skip it", {"en": 5}, "You went home and rested. +energy."]]},
    {"t": "A local charity invites you to a school visit.", "c": [
        ["Go", {"rep": 4, "fol": 80, "en": -10}, "The kids were thrilled. +reputation, -energy."],
        ["Send a signed bat", {"rep": 1, "cash": -100}, "A kind gesture. -₹100."]]},
    {"t": "A friend offers a night out before training.", "c": [
        ["Go out", {"en": -15, "fol": 60}, "Fun, but you are tired. -energy."],
        ["Stay in", {"en": 8, "mind": 1}, "Early night. +energy."]]},
    {"t": "A brand wants a quick photo shoot.", "c": [
        ["Do the shoot", {"cash": 400, "en": -8}, "Paid for an afternoon. +₹400."],
        ["Decline", {"mind": 1}, "You kept your focus on cricket."]]},
    {"t": "Your old coach calls with a tip about your technique.", "c": [
        ["Listen closely", {"bat": 1.2}, "A small technical fix. +technique."],
        ["Politely ignore", {}, "You back your own method."]]},
]
FIRST = ["Aman", "Dev", "Kunal", "Vikram", "Neil", "Sam", "Jake", "Liam", "Omar", "Ravi", "Tariq", "Zane", "Arjun", "Hamza", "Luke", "Rohan"]
LAST = ["Verma", "Khan", "Smith", "Nair", "Brown", "Singh", "Perera", "Taylor", "Iyer", "Joshi", "Walker", "Ahmed", "Reddy", "Clarke", "Shah", "Bose"]
LEGENDS = [["Kabir Rao", 9000], ["Dale Fraser", 7500], ["Imran Sheikh", 6200], ["Tom Hartley", 5000], ["Sunil Perera", 3600], ["Mark Ellis", 2600]]
GEAR_USES = [10, 12, 15]     # matches each purchased tier lasts
HOME_USES = 20               # matches a lease lasts
REST_COST = 100              # rupees per rest
GAME_START = "2026-01-01"


# ---------- v3: formats, pitches, contracts, coaching, politics ----------
STAT_FORMATS = ["T10", "T20", "ODI", "FC", "Test"]
NAT_FORMATS = ["T20", "ODI", "Test"]               # international years cycle through these
# balls per innings, run-rate exponent, wicket rate, player dismissal multiplier, player run adjustment,
# base target, extra target per level, strength coefficient, target spread, powerplay balls, draws possible
FMT = {
    "T10": dict(balls=60, rr=1.25, wk=.06, outm=1.15, vadj=.10, base=70, lvk=2.0, c=.3, spread=16, pp=18, draw=False),
    "T20": dict(balls=120, rr=1.0, wk=.05, outm=1.0, vadj=0, base=132, lvk=3.5, c=.5, spread=30, pp=36, draw=False),
    "ODI": dict(balls=300, rr=.8, wk=.033, outm=.8, vadj=-.08, base=270, lvk=6, c=.8, spread=60, pp=60, draw=False),
    "FC": dict(balls=540, rr=.45, wk=.02, outm=.6, vadj=-.25, base=250, lvk=6, c=.8, spread=70, pp=0, draw=True),
    "Test": dict(balls=540, rr=.45, wk=.02, outm=.6, vadj=-.25, base=260, lvk=7, c=.8, spread=70, pp=0, draw=True),
}
# best toss decision, best XI focus, description shown to the captain
PITCHES = {
    "Flat": {"best": "bat", "xi": "bat", "d": "A hard, flat pitch with an even bounce. Runs should flow, and it may slow down later."},
    "Green": {"best": "field", "xi": "bowl", "d": "A grassy pitch with moisture. The new ball will seam and swing early."},
    "Dusty": {"best": "bat", "xi": "bowl", "d": "A dry, dusty pitch. It is expected to turn more as the match goes on."},
    "Damp": {"best": "field", "xi": "bowl", "d": "A damp pitch under cloud cover. Bowlers will enjoy the first hour."},
}
TERM_MULT = {1: 1.0, 2: 1.08, 3: 1.15}            # longer contracts pay a little more per match
COACH_TIERS = [["Club coach", 1500, .3, 20], ["Pro coach", 8000, .6, 20], ["Elite coach", 40000, 1.0, 20]]   # name, price, bonus, matches
ACADEMIES = [["Local academy", 2000, 0, 40, .25], ["National Cricket Academy", 15000, 40, 40, .5]]          # name, price, min rep, matches, training boost
PREFS = [["Youth", "The selectors are backing young players this season."],
         ["Experience", "The selectors want experienced heads this season."],
         ["Big hitters", "The selectors want power hitters this season."],
         ["Consistency", "The selectors reward steady recent form this season."]]


# ---------- v3: formats, contracts, coaching, politics ----------
# balls per innings, run-rate factor rf, wicket factor wp, base chase score per 120 balls tb, match fee factor pay
FORMATS = {"T10": {"balls": 60, "rf": 1.25, "wp": .05, "tb": 150, "pp": .3, "pay": .6},
           "T20": {"balls": 120, "rf": 1.0, "wp": .05, "tb": 121, "pp": .3, "pay": 1.0},
           "ODI": {"balls": 300, "rf": .8, "wp": .022, "tb": 80, "pp": .2, "pay": 1.3},
           "FC": {"balls": 240, "rf": .55, "wp": .02, "tb": 72, "pp": 0, "pay": .9, "multi": True, "cap": 240},
           "Test": {"balls": 360, "rf": .5, "wp": .018, "tb": 66, "pp": 0, "pay": 1.6, "multi": True, "cap": 360}}
# competition cycle per level: [team kind, format]. From level 5 the year also includes the franchise league.
CYCLES = [[["local", "T20"], ["local", "T10"]], [["club", "T20"], ["club", "T10"]], [["district", "T20"], ["district", "FC"]],
          [["dom", "T20"], ["dom", "ODI"], ["dom", "FC"]], [["franchise", "T20"], ["dom", "ODI"], ["dom", "FC"]],
          [["franchise", "T20"], ["national", "T20"], ["national", "ODI"], ["national", "Test"]],
          [["franchise", "T20"], ["national", "T20"], ["national", "ODI"], ["national", "Test"]]]
SLOTS_OF = {"club": "club", "district": "district", "dom": "state", "franchise": "franchise"}   # kinds that sign contracts
START_MD.update({"national:T20": (6, 1), "national:ODI": (9, 1), "national:Test": (12, 1), "dom:T20": (10, 1),
                 "dom:ODI": (1, 10), "dom:FC": (11, 1), "district:FC": (6, 15), "local:T10": (6, 1), "club:T10": (6, 1)})
XIS = ["balanced", "batting", "bowling"]
SEL_PREFS = {"youth": "favour young talent", "veteran": "favour experience", "form": "pick on recent form", "star": "pick big names"}
# name, focus skills, training multiplier, fee per match, min reputation
COACHES = [["Technique coach", ["bat", "tim"], 1.35, 80, 0], ["Power-hitting coach", ["pow"], 1.45, 150, 20],
           ["Bowling coach", ["bow"], 1.45, 150, 20], ["Mental coach", ["mind"], 1.5, 200, 40],
           ["Elite batting coach", ["bat", "tim", "pow"], 1.7, 900, 150], ["Elite bowling coach", ["bow", "fld"], 1.7, 900, 150]]
# name, focus skills, skill growth per match played, fee per match, min reputation
ACADEMIES = [["Local Cricket Academy", ["bat", "bow", "fld"], .12, 60, 0], ["Fitness Institute", ["fit", "fld"], .25, 200, 30],
             ["State Academy", ["bat", "tim", "bow"], .2, 250, 60], ["Spin and Swing Academy", ["bow"], .3, 300, 100],
             ["National Cricket Academy", ["bat", "tim", "pow", "bow", "fld", "fit", "mind"], .22, 900, 200]]
EVENTS += [
    {"t": "A young teammate is catching the selectors' eye and wants your spot.", "c": [
        ["Outwork them in the nets", {"en": -10, "bat": .8}, "You sharpened up. -energy, +technique."],
        ["Mentor them", {"rep": 3, "mind": .8}, "The dressing room respects you. +reputation."],
        ["Ignore it", {}, "You carry on as normal."]]},
    {"t": "A reporter asks if the selectors are right to keep picking you.", "c": [
        ["Defend yourself", {"rep": 2, "fol": 90}, "Fans back you. +followers."],
        ["No comment", {"mind": 1}, "Calm and professional. +temperament."]]},
]


# ---------- v4: difficulty, world awards, achievements ----------
# opp = extra opposition strength, rep/train/pay/cost/inj = multipliers, sel = selection chance change
DIFFICULTY = {"normal": {"opp": 3, "rep": .8, "train": .85, "pay": .85, "cost": 1.0, "inj": 1.2, "sel": -.04, "req": 2},
              "hard": {"opp": 7, "rep": .65, "train": .7, "pay": .7, "cost": 1.3, "inj": 1.5, "sel": -.08, "req": 5},
              "legend": {"opp": 11, "rep": .5, "train": .55, "pay": .55, "cost": 1.7, "inj": 1.9, "sel": -.12, "req": 9}}
AWARD_NAMES = ["Cricketer of the Year", "Batsman of the Year", "Bowler of the Year", "All-rounder of the Year",
               "Test Batsman of the Year", "ODI Batsman of the Year", "T20 Batsman of the Year", "Emerging Player of the Year",
               "Social Star of the Year"]
ACH_NAMES = ["First fifty", "First century", "First win", "Five centuries", "1,000 career runs", "5,000 career runs",
             "10,000 career runs", "T20 debut", "ODI debut", "Test debut", "Test century", "Ten Player of the Match awards",
             "100 matches", "Captain", "First title", "Three titles", "World award winner", "Orange Cap winner",
             "100,000 followers", "1,000,000 followers", "Millionaire", "Crorepati", "International cricketer",
             "World Cup winner", "World number one", "Cricket legend", "Social media champion"]
EVENTS += [
    {"t": "A rival board member criticises your technique in the press.", "c": [
        ["Reply with runs on the field", {"mind": 1, "rep": 2}, "You let your bat do the talking."],
        ["Reply online", {"fol": 150, "rep": -2}, "Fans loved it, selectors did not. +followers, -reputation."]]},
    {"t": "A fan club invites you to a meet-and-greet.", "c": [
        ["Attend", {"fol": 200, "en": -10}, "A great day with the fans. +followers."],
        ["Send a video message", {"fol": 60}, "A small boost."]]},
    {"t": "Your physio warns that you are carrying a niggle.", "c": [
        ["Rest for a day", {"en": 10}, "Smart. +energy."],
        ["Play through it", {"en": -15, "mind": 1}, "Tough, but it cost you. -energy."]]},
    {"t": "A telecom brand offers a quick endorsement shoot.", "c": [
        ["Sign", {"cash": 1200, "en": -8}, "Easy money. +₹1,200."],
        ["Pass", {"mind": 1}, "You stayed focused."]]},
    {"t": "Your old school invites you to open a new cricket ground.", "c": [
        ["Open it", {"rep": 4, "fol": 120}, "A proud moment. +reputation."],
        ["Politely decline", {}, "Maybe next year."]]},
    {"t": "Teammates challenge you to a net session before the big match.", "c": [
        ["Join in", {"bat": .8, "en": -8}, "Sharp practice. +technique, -energy."],
        ["Watch from the side", {"en": 5}, "You conserved energy."]]},
]


# ---------- v5: paid training and unique skills ----------
TRAIN_COST = 80          # per session, multiplied by (1 + level) and difficulty cost
# id, name, group, what it does, base price (each level costs base x (level+1)^2 x (1 + 1.5 x career level))
SKILLS = [["powerplay", "Powerplay Master", "Batting", "Score faster and lose fewer wickets in the powerplay", 600],
          ["death", "Death Hitter", "Batting", "Score faster in the final overs", 600],
          ["spin", "Spin Hunter", "Batting", "Better against spin bowling", 500],
          ["pace", "Pace Destroyer", "Batting", "Better against pace bowling", 500],
          ["anchor", "Anchor", "Batting", "Fewer dismissals in the middle overs and in long innings", 500],
          ["bigmatch", "Big-Match Player", "Batting", "Rise in semi-finals and finals", 800],
          ["heli", "Helicopter Shot", "Batting", "The lofted shot pays off more often", 700],
          ["timing", "Timing Master", "Batting", "Better timing on every shot", 900],
          ["yorker", "Yorker Specialist", "Bowling", "More wickets when you bowl", 600],
          ["swing", "Swing King", "Bowling", "More wickets when you bowl", 600],
          ["mystery", "Mystery Spin", "Bowling", "More wickets when you bowl", 600],
          ["fitness", "Fitness Machine", "Body", "Matches cost less energy and injuries are rarer", 700],
          ["captain", "Captain's Mind", "Leadership", "Your team plays better when you captain", 900],
          ["media", "Media Darling", "Off the field", "Followers grow faster", 500],
          ["negotiator", "Sharp Negotiator", "Off the field", "Better contract negotiations", 700]]
SKILL_MAX = 5


# ---------- v6: a real yearly calendar ----------
# Each level has one annual calendar, in date order: (month, day, team kind, format, shape, matches).
# shape "league" = round robin plus knockouts, "series" = bilateral series against one nation.
_L = lambda k: [(1, 10, k, "T10", "league", 0), (3, 15, k, "T20", "league", 0), (7, 1, k, "ODI", "league", 0), (9, 15, k, "FC", "league", 0)]
_INT = [(1, 5, "national", "Test", "series", 3), (2, 10, "national", "ODI", "series", 3), (3, 25, "franchise", "T20", "league", 0),
        (6, 1, "franchise", "T10", "league", 0), (7, 5, "national", "T20", "series", 3), (8, 15, "national", "Test", "series", 2),
        (10, 1, "national", "ODI", "series", 3), (11, 10, "national", "T20", "series", 3)]
CAL = [_L("local"), _L("club"), _L("district"),
       [(1, 5, "dom", "ODI", "league", 0), (2, 25, "dom", "T10", "league", 0), (8, 15, "dom", "FC", "league", 0), (10, 1, "dom", "T20", "league", 0)],
       [(1, 5, "dom", "ODI", "league", 0), (3, 25, "franchise", "T20", "league", 0), (6, 1, "franchise", "T10", "league", 0), (8, 15, "dom", "FC", "league", 0)],
       _INT, _INT]


# ---------- v7: achievement money, retirement, titles ----------
RETIRE_AGE, FORCED_RETIRE_AGE = 35, 41
ACH_NAMES += ["National captain", "Series win", "Champions Trophy winner", "World Test Championship winner",
              "Hall of Fame inductee", "Greatest cricketer in the world"]
# cash paid the first time you unlock each achievement
ACH_REWARDS = {'First fifty': 1000, 'First century': 5000, 'First win': 500, 'Five centuries': 20000, '1,000 career runs': 7500, '5,000 career runs': 40000, '10,000 career runs': 125000, 'T20 debut': 1000, 'ODI debut': 2500, 'Test debut': 5000, 'Test century': 50000, 'Ten Player of the Match awards': 15000, '100 matches': 12500, 'Captain': 10000, 'First title': 15000, 'Three titles': 50000, 'World award winner': 75000, 'Orange Cap winner': 25000, '100,000 followers': 25000, '1,000,000 followers': 150000, 'Millionaire': 0, 'Crorepati': 0, 'International cricketer': 50000, 'World Cup winner': 500000, 'World number one': 250000, 'Cricket legend': 250000, 'Social media champion': 100000, 'National captain': 150000, 'Series win': 25000, 'Champions Trophy winner': 300000, 'World Test Championship winner': 400000, 'Hall of Fame inductee': 500000, 'Greatest cricketer in the world': 1000000}


# ---------- v8: a real economy ----------
TAX_RATE = [.05, .10, .15, .20, .25, .30, .35]       # withheld from match fees and sponsor pay, by career level
AGENT_FEE = .08                                      # your agent takes a share of the same income
# name, monthly cost (x one match fee at your level), follower bonus, sponsor bonus, extra energy per recharge, description
LIFESTYLES = [["Simple", 1.5, 0, 0, 0, "Modest living. Nothing flashy."],
              ["Comfortable", 3.5, .05, .05, 5, "A good home, good food, a driver."],
              ["Luxury", 9, .15, .15, 10, "Designer life: more fans, richer sponsors, better rest."],
              ["Superstar", 22, .30, .30, 15, "Entourage, security, private flights. Very expensive."]]
# id, name, kind, price, monthly upkeep, prestige (prestige lifts followers and sponsors and adds to your legacy)
ASSETS = [["car1", "Used hatchback", "Car", 5000, 150, 1], ["car2", "Executive sedan", "Car", 60000, 800, 3],
          ["car3", "Sports car", "Car", 600000, 6000, 10], ["car4", "Supercar", "Car", 6000000, 40000, 30],
          ["home1", "City flat", "Property", 150000, 1500, 5], ["home2", "Villa", "Property", 2500000, 15000, 20],
          ["home3", "Mansion", "Property", 25000000, 120000, 60], ["home4", "Private estate", "Property", 150000000, 600000, 150]]
ASSET_RESALE = .55
# id, name, what it does, salary multiplier (monthly salary = match fee x multiplier x 1.5 x level), max level 3
STAFF = [["fit", "Fitness trainer", "10% fewer injuries per level, and your fitness grows every month", .6],
         ["nutri", "Nutritionist", "+6 energy on every recharge, per level", .5],
         ["psy", "Sports psychologist", "Your temperament grows every month", .7]]
STAFF_MAX = 3
STAFF_K = 1.5          # monthly salary = match fee x multiplier x STAFF_K x level
DEBT_INTEREST = .02    # per month
# donation tiers: cost (x match fee), reputation, followers (% of your following)
DONATIONS = [[20, 3, .01], [60, 10, .03], [200, 30, .08]]
DONATION_GAP_DAYS = 60
ACH_NAMES += ["Philanthropist", "Property owner", "Supercar owner", "Debt free for a year"]
ACH_REWARDS.update({"Philanthropist": 25000, "Property owner": 0, "Supercar owner": 0, "Debt free for a year": 0})
