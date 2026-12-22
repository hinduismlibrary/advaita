import json
import requests

BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.daksa"
for suffix in (f"/page/{PATH}", f"/segments/{PATH}?offset=0&limit=2"):
    r = requests.get(BASE + suffix, timeout=60, headers={"User-Agent": "SmritiSandarbhaTranslation/1.0"})
    print("ENDPOINT", suffix, "STATUS", r.status_code, "TYPE", r.headers.get("content-type"), "BYTES", len(r.content))
    r.raise_for_status()
    try:
        data = r.json()
        print("JSON TYPE", type(data).__name__)
        if isinstance(data, dict):
            print("KEYS", list(data.keys()))
        print(json.dumps(data, ensure_ascii=False)[:12000])
    except ValueError:
        print(r.text[:12000])
