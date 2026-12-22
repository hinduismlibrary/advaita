import json
import requests

BASE = "https://indike.org/pramana/api"
S = requests.Session()
S.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
for endpoint in (
    "/page/in.niti.dharma.upasmrti.daksa~en-mt",
    "/search?q=Daksha%20Smriti%20in%3Ain.niti.dharma",
):
    r = S.get(BASE + endpoint, timeout=60)
    print("ENDPOINT", endpoint, "STATUS", r.status_code, "TYPE", r.headers.get("content-type"), "BYTES", len(r.content))
    r.raise_for_status()
    data = r.json()
    print("TOP KEYS", list(data.keys()) if isinstance(data, dict) else type(data).__name__)
    if endpoint.startswith("/page"):
        print("DOC", json.dumps(data.get("doc", {}), ensure_ascii=False)[:1800])
        print("SEGMENTS", json.dumps(data.get("segments", [])[:4], ensure_ascii=False)[:6000])
    else:
        print("SEARCH", json.dumps(data, ensure_ascii=False)[:10000])
