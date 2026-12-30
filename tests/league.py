#!/usr/bin/python3
"""A whole basketball league through the web pages: gym, league, teams, schedule,
results; the standings must be those computed here."""

import datetime
import html
import http.cookiejar
import os
import re
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

BASE = "https://127.0.0.1"
PASSWORD = os.environ["TKL_TEST_APP_PASS"]
TAG = datetime.datetime.now().strftime("%d%H%M%S")
TEAMS = [f"{n} {TAG}" for n in ("Aquile", "Falchi", "Gufi", "Merli")]
# points of the two teams in the six games: also a very close one and a rout
SCORES = [(78, 64), (81, 79), (55, 102), (70, 69), (66, 88), (91, 47)]


def fail(text):
    print("league:", text, file=sys.stderr)
    sys.exit(1)


class Forms(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.forms, self.cur, self.select, self.area = [], None, None, None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.cur = {"action": a.get("action"), "method": a.get("method", "get").lower(), "f": []}
            self.forms.append(self.cur)
        elif self.cur is None:
            return
        elif tag == "input" and a.get("name"):
            kind = a.get("type", "text")
            if kind in ("submit", "button", "file") or (kind in ("checkbox", "radio") and "checked" not in a):
                return
            self.cur["f"].append((a["name"], a.get("value") or ""))
        elif tag == "select":
            self.select = {"name": a.get("name"), "value": [], "all": [], "multiple": "multiple" in a}
        elif tag == "option" and self.select is not None:
            self.select["all"].append(a.get("value") or "")
            if "selected" in a:
                self.select["value"].append(a.get("value") or "")
        elif tag == "textarea":
            self.area = [a.get("name"), ""]

    def handle_endtag(self, tag):
        if tag == "form":
            self.cur = None
        elif tag == "select" and self.select:
            s, self.select = self.select, None
            if self.cur is not None and s["name"]:
                values = s["value"] or ([] if s["multiple"] else s["all"][:1])
                self.cur["f"] += [(s["name"], v) for v in values]
        elif tag == "textarea" and self.area:
            if self.cur is not None and self.area[0]:
                self.cur["f"].append(tuple(self.area))
            self.area = None

    def handle_data(self, data):
        if self.area:
            self.area[1] += data


class Browser:
    def __init__(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        self.op = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(self, url, data=None):
        url = urllib.parse.urljoin(BASE, html.unescape(url))
        try:
            r = self.op.open(url, urllib.parse.urlencode(data).encode() if data is not None else None, timeout=60)
            return r.status, r.geturl(), r.read().decode("utf8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, url, e.read().decode("utf8", "replace")

    def page(self, url):
        code, _, page = self.get(url)
        if code != 200:
            fail(f"{url}: {code}")
        return page

    def send(self, page, url, field, values, want=None):
        """fill in the form with that field and send it"""
        form = next((f for f in Forms(page).forms
                     if f["method"] == "post" and any(field in n for n, _ in f["f"])), None)
        if form is None:
            fail(f"{url}: no form with {field}: {messages(page)}")
        data = [x for x in form["f"] if x[0] not in values]
        for k, v in values.items():
            data += [(k, x) for x in v] if isinstance(v, list) else [(k, v)]
        code, where, page = self.get(form["action"] or url, data)
        if code != 200 or (want and want not in html.unescape(page)):
            fail(f"{url}: {code} {where} {messages(page)}")
        return page

    def fill(self, url, field, values, want=None):
        return self.send(self.page(url), url, field, values, want)


def text(page):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def messages(page):
    return [text(m)[:200] for m in re.findall(
        r'<div[^>]*class="[^"]*(?:alert|error-message|invalid-feedback)[^"]*"[^>]*>(.*?)</div>', page, re.S)][:5]


def sql(query):
    out = subprocess.run(["mariadb", "-N", "-B", "zuluru", "-e", query],
                         check=True, capture_output=True, text=True).stdout
    return [line.split("\t") for line in out.splitlines()]


def login(password, user="admin"):
    b = Browser()
    b.send(b.page("/users/login"), "/users/login", "password", {"user_name": user, "password": password})
    return b, "/users/logout" in b.page("/")


if login("turnkey")[1]:
    fail("password of the build accepted")
web, ok = login(PASSWORD)
if not ok:
    fail("admin cannot sign in")

def sign_up(first, gender, designation, size):
    """a player makes the account alone; returns the user name and the number"""
    user, url, player = first.lower() + TAG, "/users/create_account", Browser()
    # the browser does not send the fields of the children, hidden for a player
    page = re.sub(r'name="person\[relatives\][^"]*"', "", player.page(url))
    time.sleep(16)  # faster than 15 seconds it is taken for a spam program
    player.send(page, url, "user_name", {
        "person[first_name]": first, "person[last_name]": "Prova" + TAG,
        "person[mobile_phone]": "333 1234567", "user_name": user, "new_password": PASSWORD,
        "confirm_password": PASSWORD, "email": user + "@example.com",
        "person[addr_street]": "Via Roma 3", "person[addr_city]": "Parma",
        "person[addr_prov]": "Parma", "person[addr_country]": "Italy",
        "person[addr_postalcode]": "43121", "person[gender]": gender,
        "person[roster_designation]": designation, "person[birthdate]": "1990-05-01",
        "person[height]": "180", "person[shirt_size]": size, "person[skills][1][enabled]": "1",
        "person[skills][1][year_started]": "2010", "person[skills][1][skill_level]": "5"},
        "Your account has been created.")
    return user, sql(f"SELECT p.id FROM people p JOIN users u ON u.id = p.user_id WHERE u.user_name = '{user}'")[0][0]


# the profile of the administrator, with an Italian address
if not sql("SELECT 1 FROM people WHERE id = 1 AND addr_city <> ''"):
    page = web.page("/people/edit")
    names = [n for f in Forms(page).forms for n, _ in f["f"]]
    values = {"first_name": "Prova", "last_name": "Amministratore", "home_phone": "0521 123456",
              "addr_street": "Via Roma 1", "addr_city": "Parma", "addr_prov": "Parma",
              "addr_country": "Italy", "addr_postalcode": "43121",
              "gender": "Prefer not to say", "roster_designation": "Open", "height": "180", "shirt_size": "Mens Large"}
    values = {k: v for k, v in values.items() if k in names}
    web.send(page, "/people/edit", "addr_city", values)
    if not sql("SELECT 1 FROM people WHERE id = 1 AND addr_city = 'Parma'"):
        fail(f"profile not saved; fields: {names}")

# gym
gym = f"Palestra {TAG}"
web.fill("/facilities/add", "location_city", {
    "name": gym, "code": "PA" + TAG[-1], "sport": "basketball", "location_street": "Via Roma 2",
    "location_city": "Parma", "location_province": "Parma", "fields[0][num]": "1",
    "fields[0][sport]": "basketball", "fields[0][indoor]": "1", "fields[0][surface]": "hardwood",
    "fields[0][rating]": "A"}, "The facility has been saved.")
field = sql(f"SELECT f.id FROM fields f JOIN facilities a ON a.id = f.facility_id WHERE a.name = '{gym}'")[0][0]

# three Mondays, two games each: the schedule is made for the coming ones, then the
# games are moved back by four weeks to enter the results
today = datetime.date.today()
monday = today + datetime.timedelta(days=7 - today.weekday())
days = [monday + datetime.timedelta(weeks=w) for w in (0, 1, 2)]
league = f"Lega Basket {TAG}"
web.fill("/leagues/add", "sport", {
    "tie_breakers[]": ["hth", "hthpm", "pm", "gf"], "name": league, "sport": "basketball", "season": "Winter",
    "sotg_questions": "none", "numeric_sotg": "0", "display_sotg": "coordinator_only",
    "expected_max_score": "110", "divisions[0][name]": "Serie A",
    "divisions[0][open]": str(today - datetime.timedelta(days=35)),
    "divisions[0][close]": str(today + datetime.timedelta(days=60)),
    "divisions[0][roster_deadline]": str(today + datetime.timedelta(days=30)),
    "divisions[0][ratio_rule]": "co-ed", "divisions[0][schedule_type]": "roundrobin",
    "divisions[0][current_round]": "1", "divisions[0][days][_ids][]": "1"}, "The league has been saved.")
row = sql(f"SELECT l.id, d.id, l.sport FROM leagues l JOIN divisions d ON d.league_id = l.id WHERE l.name = '{league}'")
if not row or row[0][2] != "basketball":
    fail(f"league not saved with its name: {row}")
div = row[0][1]

for name in TEAMS:
    web.fill(f"/teams/add?division={div}", "shirt_colour",
             {"name": name, "shirt_colour": "blue", "division_id": div}, "The team has been saved.")
ids = {i: n for i, n in sql(f"SELECT id, name FROM teams WHERE division_id = {div}")}
if sorted(ids.values()) != sorted(TEAMS):
    fail(f"teams: {ids}")
for url in ("/teams", "/teams/letter?letter=A", f"/divisions/view?division={div}"):
    web.page(url)

# times of the gym, open to this division
for start, end in (("18:00", "19:45"), ("20:00", "21:45")):
    url = f"/game_slots/add?field={field}"
    page = web.fill(url, "game_start", {
        "game_start": start, "game_end": end, "game_date": str(days[0]), "days[]": "1",
        "weeks": "3", "divisions[_ids][]": div})
    if "confirm" in page and "game_start" in page:
        web.send(page, url, "game_start", {})
slots = sql(f"SELECT s.game_date, s.game_start FROM game_slots s JOIN divisions_gameslots d"
            f" ON d.game_slot_id = s.id WHERE d.division_id = {div}")
if len(slots) != 6 or {x[0] for x in slots} != {str(d) for d in days}:
    fail(f"times of the gym: {slots} {messages(page)}")

# schedule: everybody against everybody
url = f"/schedules/add?division={div}"
page = web.fill(url, "_options[type]", {"_options[type]": "fullround", "_options[publish]": "1"})
page = web.send(page, url, "_options", {"_options[start_date]": str(days[0])}) \
    if "_options[start_date]" in page else page
web.send(page, url, "_options", {})
games = sql("SELECT g.id, g.home_team_id, g.away_team_id, s.game_date, g.published FROM games g"
            f" JOIN game_slots s ON s.id = g.game_slot_id WHERE g.division_id = {div} ORDER BY s.game_date, s.game_start")
pairs = {frozenset(g[1:3]) for g in games}
if len(games) != 6 or len(pairs) != 6 or any(g[4] != "1" for g in games) \
        or any(len({t for g in games if g[3] == str(d) for t in g[1:3]}) != 4 for d in days):
    fail(f"schedule: {games}")

sql(f"UPDATE game_slots SET game_date = game_date - INTERVAL 28 DAY WHERE field_id = {field}")

# results
table = {i: {"W": 0, "L": 0, "P": 0, "GF": 0, "GA": 0} for i in ids}
for (game, home, away, _, _), (a, b) in zip(games, SCORES):
    if game != games[-1][0]:
        web.fill(f"/games/edit?game={game}", "home_score",
                 {"home_score": str(a), "away_score": str(b), "status": "normal"}, "The game has been saved.")
    for team, mine, other in ((home, a, b), (away, b, a)):
        t = table[team]
        t["W"] += mine > other
        t["L"] += mine < other
        t["P"] += 2 * (mine > other)
        t["GF"] += mine
        t["GA"] += other

# the last game: a woman and a man sign up, become the captains of the two teams and
# each one enters the result; when they agree it counts without the administrator
people = {}


def new_player(key, *data):
    people[key] = sign_up(*data)


jobs = [threading.Thread(target=new_player, args=x) for x in (
    (0, "Anna", "Woman", "Woman", "Womens Medium"), (1, "Bruno", "Man", "Open", "Mens Large"))]
for job in jobs:
    job.start()
for job in jobs:
    job.join()
if len(people) != 2:
    fail("players not signed up")
game, home, away = games[-1][:3]
score = SCORES[-1]
for key, team in ((0, home), (1, away)):
    user, person = people[key]
    web.fill(f"/people/approve?person={person}", "disposition", {"disposition": "approve"})
    web.fill(f"/teams/roster_add?team={team}&person={person}", "role", {"role": "captain", "position": "Guard"})
    captain, ok = login(PASSWORD, user)
    if not ok:
        fail(f"{user} cannot sign in")
    captain.page(f"/teams/roster_accept?team={team}&person={person}")
    if sql(f"SELECT role, status FROM teams_people WHERE team_id = {team} AND person_id = {person}") != [["captain", "1"]]:
        fail(f"{user} not in the team")
    page = captain.page(f"/games/submit_score?game={game}&team={team}")
    names = [n for f in Forms(page).forms for n, _ in f["f"]]
    entry = next(n for n in names if n.endswith("[score_for]"))[:-len("[score_for]")]
    captain.send(page, f"/games/submit_score?game={game}&team={team}", "[score_for]", {
        entry + "[score_for]": str(score[key]), entry + "[score_against]": str(score[1 - key])})
    if 'name="Settings' in captain.get("/settings/organization")[2]:
        fail("a captain can change the settings")
if sql(f"SELECT home_score, away_score FROM games WHERE id = {game}") != [[str(score[0]), str(score[1])]]:
    fail(f"result of the captains not accepted: {sql(f'SELECT home_score, away_score, approved_by_id FROM games WHERE id = {game}')}")

# standings: all the numbers, and the order: points, then the games among the teams
# with the same points (won, then difference)
page = text(web.page(f"/divisions/standings?division={div}"))
print(page[page.find("GF") - 60:][:420])
order = []
for team, t in table.items():
    m = re.search(re.escape(ids[team]) + r" (\d+) (\d+) (\d+) (?:(\d+) )?(\d+) (\d+) (\d+) (-?\d+)", page)
    if not m:
        fail(f"{ids[team]} not in the standings")
    won, lost, tied, _, points, made, against, diff = m.groups()
    got = tuple(map(int, (won, lost, tied, points, made, against, diff)))
    want = (t["W"], t["L"], 0, t["P"], t["GF"], t["GA"], t["GF"] - t["GA"])
    if got != want:
        fail(f"{ids[team]}: {got} instead of {want}")
    order.append((m.start(), team))


def rank(team):
    same = {t for t in table if table[t]["P"] == table[team]["P"]}
    won = diff = 0
    for (_, home, away, _, _), (a, b) in zip(games, SCORES):
        if {home, away} <= same and team in (home, away):
            d = a - b if team == home else b - a
            won, diff = won + (d > 0), diff + d
    return -table[team]["P"], -won, -diff


shown = [team for _, team in sorted(order)]
if shown != sorted(table, key=rank):
    fail(f"order of the standings: {[ids[t] for t in shown]}, not {[ids[t] for t in sorted(table, key=rank)]}")

# what a visitor sees, and the other pages of the league
visitor = Browser()
if "102" not in text(visitor.page(f"/divisions/schedule?division={div}")):
    fail("results not public")
for url in (f"/divisions/scores?division={div}", f"/divisions/fields?division={div}",
            f"/teams/schedule?team={games[0][1]}", f"/games/view?game={games[0][0]}", "/leagues/summary"):
    web.page(url)
print("basketball league: 4 teams, 6 games, standings right, last result by the two captains")
