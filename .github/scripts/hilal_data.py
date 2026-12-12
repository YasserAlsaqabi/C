# يجلب مباريات الهلال ودوري روشن ويحفظها في tv/data.json (نفس موقع الشاشة)
import json, time, urllib.request, datetime
API = "https://www.thesportsdb.com/api/v1/json/123/"
TEAM, LEAGUE = "136013", "4668"

def get(path):
    try:
        req = urllib.request.Request(API + path, headers={"User-Agent": "BaitHubna/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8") or "{}") or {}
    except Exception as e:
        print("fail", path, e)
        return {}
    finally:
        time.sleep(2.5)

events, badges = {}, {}
# نبدأ بالبيانات السابقة عشان ما تضيع مباريات الهلال اللي خلصت
try:
    old = json.load(open("tv/data.json", encoding="utf-8"))
    for e in old.get("events") or []:
        events[e["idEvent"]] = e
    badges.update(old.get("badges") or {})
except Exception:
    pass
def add(lst):
    for e in lst or []:
        if e and e.get("idEvent"):
            events[e["idEvent"]] = e

for p in ["eventsnext.php?id=" + TEAM, "eventslast.php?id=" + TEAM,
          "eventsnextleague.php?id=" + LEAGUE, "eventspastleague.php?id=" + LEAGUE]:
    j = get(p); add(j.get("events") or j.get("results"))

today = datetime.datetime.utcnow().date()
for i in range(-3, 8):
    d = today + datetime.timedelta(days=i)
    j = get("eventsday.php?d=%s&s=Soccer" % d.isoformat())
    add([e for e in (j.get("events") or []) if e.get("idLeague") == LEAGUE or TEAM in (e.get("idHomeTeam"), e.get("idAwayTeam"))])

# مباريات الجولة الحالية والسابقة من الدوري
rounds = sorted({int(e["intRound"]) for e in events.values() if e.get("idLeague") == LEAGUE and str(e.get("intRound") or "").isdigit()})
y = today.year; season = "%d-%d" % ((y, y + 1) if today.month >= 7 else (y - 1, y))
for r in set(rounds + [x - 1 for x in rounds] + [x + 1 for x in rounds]):
    if r > 0:
        j = get("eventsround.php?id=%s&r=%d&s=%s" % (LEAGUE, r, season)); add(j.get("events"))

j = get("search_all_teams.php?l=Saudi-Arabian_Pro_League")
for t in j.get("teams") or []:
    if t.get("strBadge"):
        badges[t["idTeam"]] = t["strBadge"]

# مباريات بدأت وما لها نتيجة نهائية: نسأل عنها وحدة وحدة
now = datetime.datetime.utcnow()
def ts(e):
    try: return datetime.datetime.fromisoformat((e.get("strTimestamp") or "").replace("Z", "")[:19])
    except Exception: return None
for e in list(events.values()):
    t = ts(e)
    if t and now - datetime.timedelta(days=10) < t < now - datetime.timedelta(hours=2) and (e.get("intHomeScore") in (None, "") or e.get("strStatus") not in ("FT", "AET", "PEN", "Match Finished")):
        j = get("lookupevent.php?id=" + e["idEvent"]); add(j.get("events"))
# نحذف القديم جدًا
for k, e in list(events.items()):
    t = ts(e)
    if t and t < now - datetime.timedelta(days=21):
        del events[k]

keep = ["idEvent","idLeague","strLeague","strHomeTeam","strAwayTeam","idHomeTeam","idAwayTeam","intHomeScore","intAwayScore",
        "strTimestamp","dateEvent","strTime","strStatus","strProgress","strHomeTeamBadge","strAwayTeamBadge","intRound","strVenue"]
ev = sorted(({k: e.get(k) for k in keep} for e in events.values()), key=lambda e: (e.get("strTimestamp") or e.get("dateEvent") or ""))
if not ev:
    print("no events fetched; keeping old file"); raise SystemExit(0)
with open("tv/data.json", "w", encoding="utf-8") as f:
    json.dump({"events": ev, "badges": badges}, f, ensure_ascii=False, separators=(",", ":"))
print("events", len(ev), "badges", len(badges))
