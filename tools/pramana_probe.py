import requests,json
BASE="https://indike.org/pramana/api"
S=requests.Session()
for path in ["in.niti.dharma.upasmrti.samuccaya.smrtisandarbha~en-mt","in.niti.dharma.yajnavalkya","in.niti.dharma.yajnavalkya~en-mt","in.niti.dharma.upasmrti.atri-works.atri~en-mt"]:
    for kind in ["page","segments"]:
        url=f"{BASE}/{kind}/{path}"
        params={"offset":0,"limit":3} if kind=="segments" else {}
        try:
            r=S.get(url,params=params,timeout=60)
            print("GET",kind,path,r.url,r.status_code,len(r.content))
            d=r.json()
            if kind=="page":
                print("PAGE",json.dumps({k:d.get(k) for k in ["path","title","title_en","versions","toc"]},ensure_ascii=False)[:5000])
            else:
                print("SEGS",json.dumps(d,ensure_ascii=False)[:7000])
        except Exception as e: print("ERROR",type(e).__name__,str(e))
