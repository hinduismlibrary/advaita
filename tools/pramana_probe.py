import requests, json

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session()
s.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
for endpoint in [
    "/tree/" + PATH,
    "/segments/" + PATH + "?offset=0&limit=30",
    "/segments/" + PATH + "~en-mt?offset=0&limit=30",
]:
    r = s.get(BASE + endpoint, timeout=60)
    print("REQUEST", endpoint, r.status_code, r.headers.get("content-type"), len(r.content))
    r.raise_for_status()
    d = r.json()
    print("KEYS", list(d) if isinstance(d, dict) else type(d).__name__)
    if isinstance(d, dict):
        print("META", json.dumps({k:v for k,v in d.items() if k not in ("segments","items","children")}, ensure_ascii=False)[:5000])
        arr = d.get("segments") or d.get("items") or d.get("children") or []
    else:
        arr = d
    print("ARRAY", len(arr))
    for seg in arr[:30]:
        print("SEG", json.dumps(seg, ensure_ascii=False)[:1500])
