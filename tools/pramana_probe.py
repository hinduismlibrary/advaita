import requests, json, time

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session()
s.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
offset = 0
total = None
rows = []
while total is None or offset < total:
    r = s.get(BASE + "/segments/" + PATH, params={"offset":offset,"limit":100}, timeout=60)
    r.raise_for_status()
    d = r.json()
    total = int(d["total"])
    rows.extend(d["segments"])
    nxt = d.get("next")
    if nxt is None:
        break
    offset = int(nxt)
    time.sleep(0.35)
print("FETCHED", total, len(rows))
current = None
for x in rows:
    if x.get("depth") == 1 and not x.get("parent"):
        if current:
            print("ROOT", json.dumps(current, ensure_ascii=False))
        current = {"loc":x.get("loc"),"title":x.get("title"),"label":x.get("label"),"first":None}
    elif current and current["first"] is None and x.get("scan"):
        current["first"] = {"loc":x.get("loc"),"scan":x.get("scan"),"text":(x.get("text") or "")[:120]}
if current:
    print("ROOT", json.dumps(current, ensure_ascii=False))
