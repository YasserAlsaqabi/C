# يجيب صور مختارة (Featured pictures) من ويكيميديا كومنز ويختار مجموعة جديدة كل يوم
import json, random, re, time, urllib.request, urllib.parse, datetime, html
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "BaitHubnaTV/1.0 (home TV wall art; github.com/YasserAlsaqabi/C)"}
# شتوية: ثلوج، غروب، حيوانات شتوية، وأزواج (رمز للحب بين اثنين)
QUERIES = ["snow landscape", "winter sunset", "snowy mountains sunset", "frozen lake sunset", "winter forest snow",
           "snow cabin", "aurora borealis snow", "pair of swans", "two swans", "swans winter", "penguins pair",
           "snowy owl", "arctic fox", "red fox snow", "reindeer snow", "deer snow", "polar bear", "two birds snow",
           "couple silhouette sunset", "snow hearts", "winter village evening"]
BAD = re.compile(r"nude|naked|church|cathedral|cross|crucif|temple|statue|idol|cemetery|grave|dead|corpse|war|weapon|hunt|prey|kill|blood|carcass", re.I)

def get(params):
    params.update({"format": "json", "formatversion": "2"})
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print("fail", params.get("gsrsearch"), e); return {}
    finally:
        time.sleep(3)

strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()
pool = {}
for q in QUERIES:
    j = get({"action": "query", "generator": "search", "gsrnamespace": "6", "gsrlimit": "40",
             "gsrsearch": q + ' incategory:"Featured_pictures_on_Wikimedia_Commons"',
             "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": "1920"})
    c = q
    pages = (j.get("query") or {}).get("pages") or []
    print(c, len(pages))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        w, h, title = ii.get("width") or 0, ii.get("height") or 0, p.get("title") or ""
        if not ii.get("thumburl") or not h or w / h < 1.3 or w / h > 2.4: continue
        if not re.search(r"\.(jpe?g)$", title, re.I) or BAD.search(title): continue
        m = ii.get("extmetadata") or {}
        desc = strip((m.get("ObjectName") or {}).get("value")) or re.sub(r"^File:|\.\w+$", "", title)
        pool[title] = {"u": ii["thumburl"], "t": desc[:80], "a": strip((m.get("Artist") or {}).get("value"))[:60],
                       "l": strip((m.get("LicenseShortName") or {}).get("value"))}

items = sorted(pool.values(), key=lambda x: x["u"])
print("pool", len(items))
if len(items) < 5:
    raise SystemExit(0)
random.Random(datetime.date.today().toordinal()).shuffle(items)
json.dump({"day": str(datetime.date.today()), "art": items[:15]}, open("tv/art-auto.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("saved 15")
