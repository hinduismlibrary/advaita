import requests, json
BASE = "https://indike.org/pramana/api"
PATH = "in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s = requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
for offset in [0,100,200,300,400,4800]:
    r=s.get(BASE+"/segments/"+PATH,params={"offset":offset,"limit":100},timeout=60)
    print("REQ",offset,r.status_code,len(r.content))
    d=r.json()
    print("META",d.get("total"),d.get("offset"),d.get("limit"),repr(d.get("next")),len(d.get("segments",[])))
    for x in d.get("segments",[])[:2]:
        print("ROW",json.dumps({k:x.get(k) for k in ("loc","parent","depth","kind","text","scan")},ensure_ascii=False))
