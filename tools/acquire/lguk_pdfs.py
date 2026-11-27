import urllib.request, re, time, json, os, hashlib
UA="Mozilla/5.0 (compatible; lexifina-law-archive)"
ROOT=r"C:\Users\alany\Documents\british-virgin-islands-law-src"
idx=json.load(open(os.path.join(ROOT,"leg","lguk_index.json")))
D=os.path.join(ROOT,"leg","lguk_pdf"); os.makedirs(D,exist_ok=True)
import pymupdf
for i,r in idx.items():
    if r["texts"]>0: continue
    pdfs=[p for p in r["pdf"] if p.endswith(".pdf")]
    if not pdfs: print(i,"no pdf"); continue
    u=pdfs[0]; fn=os.path.join(D,i.replace("/","_")+".pdf")
    if not os.path.exists(fn):
        try: b=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA}),timeout=120).read()
        except Exception as e: print(i,e); continue
        open(fn,"wb").write(b); time.sleep(1.5)
    d=pymupdf.open(fn); ch=sum(len(p.get_text().strip()) for p in d)
    r.update(pdf_file=fn,pdf_url=u,pages=d.page_count,chars=ch,producer=(d.metadata or {}).get("producer"),creator=(d.metadata or {}).get("creator"))
    print(i,r["title"][:55],d.page_count,"p",ch,"ch",r["producer"],r["creator"])
json.dump(idx,open(os.path.join(ROOT,"leg","lguk_index.json"),"w"),indent=1)
