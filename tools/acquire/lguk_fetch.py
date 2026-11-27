"""Fetch legislation.gov.uk Orders in Council made for the Virgin Islands (CLML XML, as made). Paced 1.5 s."""
import urllib.request, re, time, json, os
UA="Mozilla/5.0 (compatible; lexifina-law-archive)"
ROOT=r"C:\Users\alany\Documents\british-virgin-islands-law-src"
D=os.path.join(ROOT,"leg","lguk"); os.makedirs(D,exist_ok=True)
SKIP=("eur/","Tax","Taxation")
items=[(i.replace("http://www.legislation.gov.uk/id/",""),t) for i,t in json.load(open(os.path.join(ROOT,"probe","lguk.json")))]
out={}
for i,t in items:
    if i.startswith("eur/") or re.search(r"Tax",t): continue
    fn=os.path.join(D,i.replace("/","_")+".xml")
    if not os.path.exists(fn):
        for att in range(4):
            try:
                b=urllib.request.urlopen(urllib.request.Request(f"https://www.legislation.gov.uk/{i}/made/data.xml",headers={"User-Agent":UA}),timeout=120).read(); break
            except urllib.error.HTTPError as e:
                b=b""; print(i,e.code); break
            except Exception as e:
                print("retry",i,e); time.sleep(10); b=b""
        open(fn,"wb").write(b); time.sleep(1.5)
    s=open(fn,encoding="utf8",errors="replace").read()
    cif=re.findall(r'<ukm:ComingIntoForce>.*?</ukm:ComingIntoForce>',s,re.S)
    dates=re.findall(r'Date="(\d{4}-\d{2}-\d{2})"',cif[0]) if cif else []
    made=re.search(r'<ukm:Made Date="([\d-]+)"',s)
    body=len(re.findall(r"<Text>",s))
    pdf=re.findall(r'<ukm:Alternative[^>]*URI="([^"]+)"',s)
    out[i]=dict(title=t,made=made.group(1) if made else None,cif=dates,texts=body,bytes=len(s),pdf=pdf[:2])
    print(i,"|",t[:60],"| made",out[i]["made"],"cif",dates,"texts",body,"pdf",len(pdf))
json.dump(out,open(os.path.join(ROOT,"leg","lguk_index.json"),"w"),indent=1)
