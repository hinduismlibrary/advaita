import requests,json
BASE="https://indike.org/pramana/api"
terms=["manu","narada","atri","visnu","samvarta","daksa","angiras","satatapa","parasara","harita","yajnavalkya","katyayana","apastamba","sankha","likhita","vasistha","usanas","brhaspati","vyasa","devala","prajapati","asvalayana","baudhayana","gautama","yama","aruna","pulastya","budha","kasyapa","vyaghrapada","kapila","vadhula","visvamitra","lohita","narayana","sandilya","kanva","dalbhya","bharadvaja","markandeya","laugakshi"]
clauses=[]
for t in terms:
    clauses.append(f"lower(path) LIKE '%{t}%' OR lower(title) LIKE '%{t}%' OR lower(title_en) LIKE '%{t}%'")
q="SELECT path,kind,title,title_en,summary,nseg,nwords,default_tr FROM doc WHERE path LIKE 'in.niti.dharma.%' AND kind='text' AND ("+" OR ".join(f"({c})" for c in clauses)+") ORDER BY path"
r=requests.post(BASE+"/sql",json={"sql":q},timeout=120)
print("STATUS",r.status_code,len(r.content))
d=r.json()
for row in d.get("rows",[]): print("DOC",json.dumps(row,ensure_ascii=False))
