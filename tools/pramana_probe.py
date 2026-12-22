import requests,json
q="⟦0001⟧योगीश्वरं याज्ञवल्क्यं सम्पूज्य मुनयोऽब्रुवन् । वर्णाश्रमेतराणां नो ब्रूहि धर्मानशेषतः ॥\n⟦0002⟧मिथिलास्थः स योगीन्द्रः क्षणं ध्यात्वाब्रवीन्मुनीन् । यस्मिन्देशे मृगः कृष्णस्तस्मिन्दर्मान्निबोधत ॥"
r=requests.get("https://translate.googleapis.com/translate_a/single",params={"client":"gtx","sl":"sa","tl":"en","dt":"t","q":q},timeout=60)
print("MARKER",r.status_code,r.text)
