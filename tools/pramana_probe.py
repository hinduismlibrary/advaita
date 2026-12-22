import requests, json
BASE="https://indike.org/pramana/api"
s=requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
q="""SELECT path,kind,title,title_en,summary,nseg,nwords,default_tr
FROM doc WHERE path LIKE 'in.niti.dharma.upasmrti.%' AND kind='text'
ORDER BY path"""
r=s.post(BASE+"/sql",json={"sql":q},timeout=120)
print("STATUS",r.status_code,len(r.content))
d=r.json()
print("ROWS",len(d.get("rows",[])))
for row in d.get("rows",[]):
    path,title,title_en,summary,nseg,nwords,default_tr=row[0],row[2],row[3],row[4],row[5],row[6],row[7]
    keys=" ".join([path.lower(),(title or "").lower(),(title_en or "").lower()])
    terms=["atri","narad","visnu","samvarta","daksa","angiras","satatapa","parasara","harita","yama","sankha","likhita","vasistha","usanas","brhaspati","vyasa","devala","prajapati","asvalayana","baudhayana","gautama","aruna","pulastya","budha","kasyapa","vyaghrapada","kapila","vadhula","visvamitra","lohita","narayana","sandilya","kanva","dalbhya","bharadvaja","markandeya","laugakshi"]
    if any(t in keys for t in terms):
        print("DOC",json.dumps(row,ensure_ascii=False))
