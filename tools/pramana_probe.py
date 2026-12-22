import requests, json

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session()
s.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
p = s.get(BASE + "/page/" + PATH, timeout=60).json()
print("TOC_KEYS", p.get("toc_total"), type(p.get("toc")).__name__)
for x in (p.get("toc") or []):
    print("TOC", json.dumps(x, ensure_ascii=False))
for suffix in ["", "~en-mt"]:
    path = PATH + suffix
    r = s.get(BASE + "/segments/" + path, params={"offset":0,"limit":5000}, timeout=120)
    r.raise_for_status()
    d = r.json()
    segs = d.get("segments", [])
    print("ALL", path, "total", d.get("total"), "n", len(segs), "next", d.get("next"))
    for x in segs:
        if x.get("text") and x.get("kind") != "verse":
            print("HEAD", json.dumps({k:x.get(k) for k in ("loc","parent","depth","kind","label","title","text")}, ensure_ascii=False))
