import requests
BASE="https://indike.org/pramana/api"
s=requests.Session(); s.headers.update({"User-Agent":"SmritiSandarbhaTranslation/1.0"})
for q in [
"""SELECT d.path,d.kind,d.title,d.title_en,d.summary,d.nseg,d.nwords,d.default_tr,p.repo,p.file,p.edition
FROM doc d LEFT JOIN provenance p ON p.doc_id=d.id
WHERE lower(coalesce(p.edition,'')) LIKE '%gurumandal%'
   OR lower(coalesce(p.file,'')) LIKE '%smriti% sandarbh%'
ORDER BY d.path""",
"""SELECT path,kind,title,title_en,summary,nseg,nwords,default_tr
FROM doc WHERE lower(path) LIKE '%smrtisandarbha%' OR lower(title) LIKE '%smṛtisandarbha%'
ORDER BY path"""
]:
 r=s.post(BASE+"/sql",json={"sql":q},timeout=60)
 print("STATUS",r.status_code,len(r.content),r.text)
