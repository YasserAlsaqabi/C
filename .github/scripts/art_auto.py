# يجيب صور مختارة (Featured pictures) من ويكيميديا كومنز ويختار مجموعة جديدة كل يوم
import json, random, re, time, urllib.request, urllib.parse, datetime, html
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "BaitHubnaTV/1.0 (home TV wall art; github.com/YasserAlsaqabi/C)"}
# شتوية: ثلوج، غروب، حيوانات شتوية، وأزواج (رمز للحب بين اثنين)
# كل بحث ومعه شرط لازم يتحقق في اسم الصورة (عشان نضمن إنها شتوية أو زوجين فعلًا)
WINTER = r"snow|winter|frost|ice|frozen|blizzard|schnee|winter|zima|zimow|зим|снег|hiver|neige|invierno|nieve|inverno|neve|vinter|talvi|lumi"
SUN = r"sunset|sunrise|dusk|dawn|golden hour|sonnenaufgang|sonnenuntergang|закат|рассвет|coucher|lever du soleil|atardecer|amanecer|tramonto|alba"
PAIR = r"pair|couple|two |swans\b|penguins|together|paar|пара"
QUERIES = [("snow landscape", WINTER), ("winter sunset", WINTER + "|" + SUN), ("snowy mountains sunset", WINTER + "|" + SUN),
           ("winter forest", WINTER), ("frozen lake", WINTER), ("aurora snow", r"aurora"),
           ("winter sunrise", WINTER + "|" + SUN), ("sunset mountains", SUN), ("sunset sea", SUN),
           ("swans", PAIR), ("swans winter", PAIR), ("penguins", PAIR), ("cranes pair", PAIR),
           ("snowy owl", r"owl|bubo"), ("arctic fox", r"fox|vulpes"), ("red fox snow", WINTER), ("reindeer", r"reindeer|rangifer"),
           ("polar bear", r"polar bear|ursus maritimus"), ("deer snow", WINTER), ("birds snow", WINTER)]
BAD = re.compile(r"nude|naked|church|cathedral|cross|crucif|temple|statue|idol|cemetery|grave|dead|corpse|war|weapon|hunt|prey|kill|blood|carcass|andromeda|leda|myth|painting|engraving|print|drawing|museum|observatory|plastic|led |nest|egg|juvenile|cygnet|chick|desert|dune|cars?\b|road|city|street|people|man\b|woman|tourist|starv|sad|lonely|dying|injur|endanger|sculpture|town hall|zoo|museum|pleco|fish|catch|eating|feeding", re.I)

def get(params):
    params.update({"format": "json", "formatversion": "2"})
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        if "429" in str(e):
            time.sleep(20)
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read().decode("utf-8"))
            except Exception as e2:
                e = e2
        print("fail", params.get("gsrsearch"), e); return {}
    finally:
        time.sleep(6)

strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()
pool = {}
for q, must in QUERIES:
    j = get({"action": "query", "generator": "search", "gsrnamespace": "6", "gsrlimit": "40",
             "gsrsearch": q + ' incategory:Quality_images',
             "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": "1920"})
    c = q
    pages = (j.get("query") or {}).get("pages") or []
    if not pages:   # أحيانًا يرجع فاضي بسبب الضغط، نعيد مرة بعد انتظار
        time.sleep(15); j = get({"action": "query", "generator": "search", "gsrnamespace": "6", "gsrlimit": "40",
             "gsrsearch": q + ' incategory:Quality_images', "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": "1920"})
        pages = (j.get("query") or {}).get("pages") or []
    print(c, len(pages))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        w, h, title = ii.get("width") or 0, ii.get("height") or 0, p.get("title") or ""
        if not ii.get("thumburl") or not h or w / h < 1.3 or w / h > 2.4: continue
        if not re.search(r"\.(jpe?g)$", title, re.I) or BAD.search(title): continue
        if not re.search(must, title, re.I): continue
        m = ii.get("extmetadata") or {}
        desc = strip((m.get("ObjectName") or {}).get("value")) or re.sub(r"^File:|\.\w+$", "", title)
        pool[ii["thumburl"]] = {"u": ii["thumburl"], "t": desc[:80], "a": strip((m.get("Artist") or {}).get("value"))[:60],
                       "l": strip((m.get("LicenseShortName") or {}).get("value"))}

try:
    for x in json.load(open("tv/art-pool.json", encoding="utf-8")):
        if not BAD.search(x.get("t", "")): pool.setdefault(x["u"], x)
except Exception:
    pass
items = sorted(pool.values(), key=lambda x: x["u"])
json.dump(items, open("tv/art-pool.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("pool", len(items))
if len(items) < 5:
    raise SystemExit(0)
random.Random(datetime.date.today().toordinal()).shuffle(items)
json.dump({"day": str(datetime.date.today()), "art": items[:15]}, open("tv/art-auto.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("saved 15")
