import requests,json
BASE="https://indike.org/pramana/api"
s=requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
q="""SELECT path,kind,title,title_en,summary,nseg,nwords,default_tr
FROM doc WHERE path LIKE 'in.niti.dharma.%' AND kind='text' AND default_tr IS NOT NULL
ORDER BY path"""
r=s.post(BASE+"/sql",json={"sql":q},timeout=120); print("STATUS",r.status_code,len(r.content))
d=r.json()
terms=["manu","narad","atri","visnu","samvarta","daksa","angiras","satatapa","parasara","harita","yajnavalkya","katyayana","apastamba","sankha","likhita","vasistha","usanas","brhaspati","vyasa","devala","prajapati","asvalayana","baudhayana","gautama","yama","aruna","pulastya","budha","kasyapa","vyaghrapada","kapila","vadhula","visvamitra","lohita","narayana","sandilya","kanva","dalbhya","bharadvaja","markandeya","laugakshi"]
for row in d.get("rows",[]):
    path,title,title_en,summary,nseg,nwords,tr=row[0],row[2],row[3],row[4],row[5],row[6],row[7]
    keys=" ".join([path.lower(),(title or "").lower(),(title_en or "").lower()])
    matches=[t for t in terms if t in keys]
    if matches: print("DOC",json.dumps(row,ensure_ascii=False))
