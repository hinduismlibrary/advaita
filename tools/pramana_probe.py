import requests,json
s=requests.Session()
texts=[
("sa","yogīśvaraṃ yājñavalkyaṃ saṃpūjya munayo 'bruvan / varṇāśrametarāṇāṃ no brūhi dharmān aśeṣataḥ"),
("auto","yogīśvaraṃ yājñavalkyaṃ saṃpūjya munayo 'bruvan / varṇāśrametarāṇāṃ no brūhi dharmān aśeṣataḥ"),
("sa","योगीश्वरं याज्ञवल्क्यं सम्पूज्य मुनयोऽब्रुवन् । वर्णाश्रमेतराणां नो ब्रूहि धर्मानशेषतः ॥")
]
for sl,t in texts:
 r=s.get("https://translate.googleapis.com/translate_a/single",params={"client":"gtx","sl":sl,"tl":"en","dt":"t","q":t},timeout=60)
 print("GOOGLE",sl,r.status_code,len(r.content),r.text[:3000])
