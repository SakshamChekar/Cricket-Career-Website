# Cricket Career (Python + Flask)

A single-player cricketer career simulation. The game rules and saves are in Python; the browser only draws the screens.

## Run it
1. Open this folder in VS Code (File > Open Folder).
2. Open a terminal (Ctrl+`) and run:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)   or   source .venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   python app.py
   ```
3. Open http://127.0.0.1:5000 in your browser. Press F5 in VS Code to run with the debugger instead. (Flask's own debug mode is off by default; set `CRICKET_DEBUG=1` to turn it on, on your own computer only.)

Saves are JSON files in `saves/` (three slots), so they survive browser changes.

## What is in the game
- **A real yearly calendar:** every year at every level has its own T10, T20, ODI and multi-day season, in date order and in the right months, so you play all formats each year. Local, club and district cricket have T10, T20, 50-over and 2-day or 3-day leagues. State level has the national domestic tournaments (for example the Ranji Trophy for India). Franchise cricket has a T20 league and a T10 league. Test cricket and series arrive at the International level, which is where Test cricket belongs in real life.
- **International cricket:** bilateral T20, ODI and Test series against one nation (best of 3, 2 or 1, with the World Test Championship Final), plus world events: the ICC T20 World Cup in even years and the ICC Cricket World Cup every four years. The franchise T20 and T10 leagues run alongside.
- **Named players on both sides:** the world's 30 stars belong to their countries and to franchises. Bowlers are named in the commentary, and every match ends with a scorecard for both teams, so you play with and against the same stars year after year.
- **Country:** chosen once at the start and locked. Your leagues and national team come from it (real cities, regions and tournament names).
- **Contracts:** offers each season (an auction for franchise leagues) with a salary cap per team. Negotiate to start a bidding war, sign for 1 to 3 seasons, get retained while your deal runs, pay a release clause to leave, and use the mid-season transfer window.
- **Captaincy:** get offered the armband, pick your XI (balanced, batting or bowling), call the toss and choose to bat or chase. Four defeats in a row can cost you the captaincy.
- **Selection politics:** selectors have tastes (youth, experience, form or big names) and a rival fights for your place. Meet the selectors to win them over.
- **Coaches and academies:** hire a personal coach for faster training, or join an academy so focus skills grow after each match. Both charge per match.
- **Time:** a real calendar. You age on your birthday, so youngsters improve and veterans decline.
- **A real economy:** match fees and sponsor money arrive after tax (5% at the lowest level, 35% at the top) and your agent's 8% cut. Rent, upkeep and salaries fall due every 30 days of game time, and unpaid bills become debt with 2% monthly interest. Debt is repaid from your earnings first, and blocks sponsors and big purchases. Season prizes and sponsor pay are modest, so money stays meaningful.
- **Where the money goes:** a lifestyle (Simple to Superstar) that brings fans and better sponsors, cars and property with upkeep and prestige, a support team (fitness trainer, nutritionist, psychologist) with monthly salaries, charity, kit and rented homes that wear out, paid training and recharging (all rising with your career level), skills, coaches and academies. At 0 energy you cannot play.
- **Goals that keep you playing:** three season objectives each competition with instant cash and reputation, an "Almost there" list of the achievements you are closest to, a playoff race tracker, personal-best alerts and a "Play next match" button.
- **Unique skills:** 15 signature skills (Powerplay Master, Death Hitter, Spin Hunter, Helicopter Shot, Yorker Specialist, Fitness Machine, Captain's Mind, Media Darling and more), each with 5 levels bought with money. They really change matches, and higher levels also need reputation.
- **Rankings:** rival players age, improve, decline and retire, so the world rankings keep moving.
- **Difficulty:** Normal, Hard or Legend, chosen at the start. Harder levels mean stronger opposition, slower training, lower pay, higher costs and injury risk, harder selection and higher promotion standards. Even Normal is no walkover, and you lose matches.
- **Social media competition:** 30 world cricketers have followings that grow and shift. Rank against them, post, and fight weekly trending battles against bigger names. Followers fade if you go quiet, and sponsors need followers as well as reputation.
- **World Cricket Awards every calendar year:** Cricketer of the Year, Batsman, Bowler, All-rounder, Test, ODI and T20 Batsman, Emerging Player and Social Star of the Year, won against the whole world.
- **World rankings** overall and for T20, ODI and Test, plus a records card, a calendar of upcoming competitions and 27 achievements.
- **Achievements pay cash:** 33 achievements, each paying a reward the first time you unlock it (for example ₹10,000 for a first century, ₹1,000,000 for a World Cup win).
- **Retirement:** retire any time from age 35, or you retire automatically at 41. Retiring brings a testimonial match and a place in the ICC Hall of Fame if your legacy is big enough.
- **Captaincy:** get offered it, or ask the board for it. Captain your franchise or your country.
- **Titles and the all-time table:** hold titles such as World Number One (overall and per format), National Captain, ICC Hall of Fame and Greatest Cricketer in the World. The all-time table moves every year: new stars climb, old legends fade, and you can overtake them.
- **Internet life, injuries, Hall of Fame.**



## Structure
- `app.py`  Flask server and JSON API
- `cricket/data.py`  levels, countries, leagues, sponsors, events, shop items
- `cricket/clock.py`  calendar, birthdays, ageing, year-end hook
- `cricket/engine.py`  player rules, match engine for every format, toss, ratings, earnings
- `cricket/league.py`  competitions, contracts, negotiation, transfers, fixtures, table, playoffs, awards
- `cricket/world.py`  followers, news, sponsors, events, injuries, rankings, selection politics, coaching
- `cricket/storage.py`  save slots (atomic JSON writes in `saves/`)
- `templates/index.html`, `static/`  the browser interface
- `tests/test_game.py`  run with `python -m unittest discover tests`

## Next steps
Interactive bowling and fielding, player appearance options.

## Safety and reliability
- Requests from other websites are refused, and every request must be JSON, so a web page you visit cannot change your saves.
- Requests are handled one at a time and saves are written atomically, so double-clicking buttons cannot corrupt a career.
- A damaged save file is reported in the slot list and kept as a backup copy instead of being overwritten.
