# يجيب لوحات فنية عالمية (ملكية عامة) من متحف شيكاغو للفنون، ويختار مجموعة جديدة كل يوم
import json, random, re, time, urllib.request, urllib.parse, datetime
API = "https://api.artic.edu/api/v1/artworks/search"
QUERIES = ["landscape", "seascape", "garden", "mountains", "river", "harbor", "snow landscape",
           "autumn", "sunset", "village", "forest", "lake", "coast", "flowers still life", "boats"]
BAD = re.compile(r"nude|naked|bath|venus|nymph|odalisque|adam|eve\b|crucif|martyr|saint|st\.|madonna|virgin|christ|jesus|god|goddess|angel|cupid|bacchus|satyr|battle|death|dead|skull|war|hell|devil|church|cathedral|temple|idol|buddha|wine|tavern|bather|woman|women|girl|lady|portrait", re.I)

def search(q):
    params = {"q": q, "query[term][is_public_domain]": "true", "limit": "60",
              "fields": "id,title,artist_title,image_id,thumbnail,classification_title,term_titles"}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers={"AIC-User-Agent": "BaitHubna (home TV screen)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print("fail", q, e); return {}
    finally:
        time.sleep(1.5)

pool, iiif = {}, "https://www.artic.edu/iiif/2"
for q in QUERIES:
    j = search(q)
    iiif = (j.get("config") or {}).get("iiif_url") or iiif
    for a in j.get("data") or []:
        th = a.get("thumbnail") or {}
        w, h = th.get("width") or 0, th.get("height") or 0
        text = " ".join([a.get("title") or "", " ".join(a.get("term_titles") or [])])
        if not a.get("image_id") or not w or not h or w / h < 1.3: continue
        if "painting" not in (a.get("classification_title") or "").lower(): continue
        if BAD.search(text): continue
        pool[a["id"]] = {"u": "%s/%s/full/1686,/0/default.jpg" % (iiif, a["image_id"]),
                         "t": a.get("title") or "", "a": a.get("artist_title") or ""}

items = sorted(pool.values(), key=lambda x: x["u"])
print("pool", len(items))
if len(items) < 5:
    raise SystemExit(0)
day = datetime.date.today().toordinal()
random.Random(day).shuffle(items)
json.dump({"day": str(datetime.date.today()), "art": items[:15]}, open("tv/art-auto.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("saved", len(items[:15]))
