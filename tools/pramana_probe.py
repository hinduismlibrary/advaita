import requests, json, time
BASE="https://indike.org/pramana/api"
PATH="in.niti.dharma.upasmrti.samuccaya.smrtisandarbha"
s=requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
r=s.get(BASE+"/segments/"+PATH,params={"offset":0,"limit":100},timeout=60); r.raise_for_status()
d=r.json(); total=int(d["total"]); rows=list(d["segments"])
for offset in range(100,total,100):
    r=s.get(BASE+"/segments/"+PATH,params={"offset":offset,"limit":100},timeout=60)
    r.raise_for_status(); page=r.json(); rows.extend(page["segments"])
    if offset % 1000 == 0: print("PROGRESS",offset,len(rows),flush=True)
    time.sleep(0.45)
print("FETCHED",total,len(rows))
roots=[]
cur=None
for x in rows:
    if x.get("depth")==1 and not x.get("parent"):
        cur={"loc":x.get("loc"),"title":x.get("title"),"label":x.get("label"),"first":None}
        roots.append(cur)
    elif cur and cur["first"] is None and x.get("scan"):
        cur["first"]={"loc":x.get("loc"),"scan":x.get("scan"),"text":(x.get("text") or "")[:70]}
for root in roots: print("ROOT",json.dumps(root,ensure_ascii=False))
