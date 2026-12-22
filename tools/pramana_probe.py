import requests
BASE="https://indike.org/pramana/api"
s=requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
q="""SELECT path,kind,stem,title,title_en,summary,nseg,nwords,default_tr
FROM doc WHERE lower(path) LIKE '%smrtisandarbha%' OR lower(title) LIKE '%smṛtisandarbha%'
ORDER BY path"""
r=s.post(BASE+"/sql",json={"sql":q},timeout=60)
print("STATUS",r.status_code,len(r.content),r.text)
