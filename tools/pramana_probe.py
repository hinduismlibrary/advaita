import requests, json

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session()
s.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
r = s.get(BASE + "/schema", timeout=60)
print("SCHEMA", r.status_code, r.text[:10000])
q = """SELECT s.loc, s.parent, s.depth, s.kind, s.label, s.title, s.text
FROM segment s JOIN doc d ON d.id=s.doc_id
WHERE d.path='""" + PATH + """'
ORDER BY s.ord LIMIT 5000"""
r = s.post(BASE + "/sql", json={"sql": q}, timeout=120)
print("SQL", r.status_code, r.headers.get("content-type"), len(r.content), r.text[:3000])
