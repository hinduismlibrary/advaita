import time
import requests

BASE = "https://indike.org/pramana/api"
S = requests.Session()
S.headers.update({"User-Agent": "SmritiSandarbhaTranslation/1.0"})
TITLES = [
    "Manu", "Narada's Manu Text", "Atri", "Atri Collection",
    "First Vishnu Text", "Vishnu", "Samvarta", "Daksha", "Angiras", "Shatatapa",
    "Parashara", "Great Parashara", "Short Harita", "Elder Harita",
    "Yajnavalkya", "Katyayana", "Apastamba", "Short Shankha", "Shankha", "Likhita",
    "Shankha and Likhita", "Vasishtha", "Aushanas Collection", "Aushanas",
    "Brihaspati", "Short Vyasa", "Vyasa", "Devala", "Prajapati",
    "Short Ashvalayana", "Baudhayana", "Gautama", "Elder Gautama", "Yama",
    "Short Yama", "Great Yama", "Aruna", "Pulastya", "Budha", "Vasishtha",
    "Great Yoga Yajnavalkya", "Brahma's Yajnavalkya Collection", "Kashyapa",
    "Vyaghrapada", "Kapila", "Vadhula", "Vishvamitra", "Lohita", "Narayana",
    "Shandilya", "Kanva", "Dalbhya", "Angirasa", "Bharadvaja", "Markandeya",
    "Laugakshi"
]
ALIASES = {
    "Narada's Manu Text": "Naradiya Manusmriti",
    "First Vishnu Text": "Vishnu Smriti Mahatmya",
    "Great Parashara": "Brihat Parashara Smriti",
    "Short Harita": "Laghu Harita Smriti",
    "Elder Harita": "Vriddha Harita Smriti",
    "Short Shankha": "Laghu Shankha Smriti",
    "Shankha and Likhita": "Shankha Likhita Smriti",
    "Aushanas Collection": "Aushanasa Samhita",
    "Aushanas": "Aushanasa Smriti",
    "Short Vyasa": "Laghu Vyasa Smriti",
    "Short Ashvalayana": "Laghu Ashvalayana Smriti",
    "Elder Gautama": "Vriddha Gautama Smriti",
    "Short Yama": "Laghu Yama Smriti",
    "Great Yama": "Brihad Yama Smriti",
    "Great Yoga Yajnavalkya": "Brihad Yoga Yajnavalkya",
    "Brahma's Yajnavalkya Collection": "Brahmokt Yajnavalkya Samhita",
}
def norm(s):
    return "".join(ch.lower() for ch in s or "" if ch.isalnum())
for i, title in enumerate(TITLES, 1):
    if title in {"Manu", "Atri Collection"}:
        print(f"{i:02d}\t{title}\tKEEP_EXISTING")
        continue
    q = ALIASES.get(title, title) + " in:in.niti.dharma"
    try:
        r = S.get(BASE + "/search", params={"q": q}, timeout=60)
        r.raise_for_status()
        data = r.json()
        candidates = []
        seen = set()
        for item in (data.get("meaning") or {}).get("items", []):
            path = item.get("path")
            work = item.get("work") or {}
            if not path or path in seen:
                continue
            seen.add(path)
            en = item.get("en") or {}
            cand = (path, work.get("title_en") or work.get("title") or "", bool(en.get("mt")), en.get("path") or "")
            candidates.append(cand)
        # Exact title matches first, then matches with available MT, then the search score order.
        candidates.sort(key=lambda c: (norm(c[1]) != norm(ALIASES.get(title, title)), not c[2]))
        if not candidates:
            print(f"{i:02d}\t{title}\tNO_MATCH")
        else:
            c = candidates[0]
            print(f"{i:02d}\t{title}\t{c[0]}\t{c[1]}\tMT={c[2]}\t{c[3]}")
            for alt in candidates[1:4]:
                print(f"  ALT\t{alt[0]}\t{alt[1]}\tMT={alt[2]}\t{alt[3]}")
    except Exception as e:
        print(f"{i:02d}\t{title}\tERROR\t{type(e).__name__}: {e}")
    time.sleep(0.65)
