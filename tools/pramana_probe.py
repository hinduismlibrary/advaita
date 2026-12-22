import requests, json

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session()
s.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
for path in [PATH, PATH + "~en-mt"]:
    r = s.get(BASE + "/page/" + path, timeout=60)
    print("REQUEST", path, r.status_code, r.headers.get("content-type"), len(r.content))
    r.raise_for_status()
    d = r.json()
    print("DOC", json.dumps(d.get("doc"), ensure_ascii=False))
    print("VERSIONS", json.dumps(d.get("versions"), ensure_ascii=False)[:4000])
    print("PROVENANCE", json.dumps(d.get("provenance"), ensure_ascii=False)[:4000])
    print("COUNTS", d.get("total"), d.get("toc_total"), "segments", len(d.get("segments", [])))
    for seg in (d.get("segments") or [])[:25]:
        print("SEG", json.dumps({k:seg.get(k) for k in ("loc","parent","depth","kind","label","title","text")}, ensure_ascii=False))
