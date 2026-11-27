"""Fetch legislation.gov.uk instruments whose titles name the Overseas Territories, Caribbean Territories, West Indies,
Dependent Territories or Colonies (Orders in Council and Acts that extend to the Virgin Islands among other territories).
Each item's XML as made (or as enacted); for items with no XML text, the PDF legislation.gov.uk serves and its text layer.
Writes leg/ot/*.xml, leg/ot_pdf/*.pdf and leg/ot_index.json. Adaptive pacing (tools/net.py): starts 1 in flight ~1 s apart.

python -I tools/ot_fetch.py probe/lguk_ot.json [probe/lguk_ot2.json ...]"""
import json, os, re, sys, time, threading
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import net  # noqa: E402

D = os.path.join(ROOT, "leg", "ot"); os.makedirs(D, exist_ok=True)
PD = os.path.join(ROOT, "leg", "ot_pdf"); os.makedirs(PD, exist_ok=True)
LOG = os.path.join(ROOT, "progress.log")
STOP = os.path.join(ROOT, "STOP")
lock = threading.Lock()


def log(m):
    with lock, open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "ot " + m + "\n")


net.set_logger(log)
items = {}
for fp in sys.argv[1:]:
    for i, t in json.load(open(os.path.join(ROOT, fp), encoding="utf8")).items():
        k = i.replace("http://www.legislation.gov.uk/id/", "")
        if k.split("/")[0] in ("uksi", "uksro", "ukpga", "ukla", "ukcm"):
            items[k] = t
prev = json.load(open(os.path.join(ROOT, "leg", "lguk_index.json"), encoding="utf8"))
items = {k: t for k, t in items.items() if k not in prev}
IDX = os.path.join(ROOT, "leg", "ot_index.json")
out = json.load(open(IDX, encoding="utf8")) if os.path.exists(IDX) else {}
log(f"start: {len(items)} items, {len(out)} indexed already")


def one(k, t):
    if os.path.exists(STOP):
        return
    fn = os.path.join(D, k.replace("/", "_") + ".xml")
    ver = "enacted" if k.startswith("ukpga") else "made"
    if not os.path.exists(fn) or os.path.getsize(fn) == 0:
        st, b, h = net.fetch(f"https://www.legislation.gov.uk/{k}/{ver}/data.xml")
        if net.blocked(st, b):
            log(f"STOP: HTTP {st} or challenge at {k}"); open(STOP, "w").write("blocked\n"); return
        if st != 200:
            log(f"{k} HTTP {st}"); return
        open(fn, "wb").write(b)
    s = open(fn, encoding="utf8", errors="replace").read()
    cif = re.findall(r'<ukm:ComingIntoForce>.*?</ukm:ComingIntoForce>', s, re.S)
    dates = re.findall(r'Date="(\d{4}-\d{2}-\d{2})"', cif[0]) if cif else []
    made = re.search(r'<ukm:(?:Made|EnactmentDate) Date="([\d-]+)"', s)
    body = len(re.findall(r"<Text>", s))
    pdf = [p for p in re.findall(r'<ukm:Alternative[^>]*URI="([^"]+)"', s) if p.endswith(".pdf")]
    r = dict(title=t, made=made.group(1) if made else None, cif=dates, texts=body, bytes=len(s), pdf=pdf[:2],
             vi=bool(re.search(r"Virgin\s+Islands", s)), ver=ver)
    if body == 0 and pdf:
        pf = os.path.join(PD, k.replace("/", "_") + ".pdf")
        if not os.path.exists(pf) or os.path.getsize(pf) == 0:
            st, b, h = net.fetch(pdf[0])
            if net.blocked(st, b):
                log(f"STOP: HTTP {st} or challenge at {pdf[0]}"); open(STOP, "w").write("blocked\n"); return
            if st == 200:
                open(pf, "wb").write(b)
        if os.path.exists(pf):
            try:
                import pymupdf
                d = pymupdf.open(pf)
                txt = "".join(p.get_text() for p in d)
                r.update(pdf_file=pf, pdf_url=pdf[0], pages=d.page_count, chars=len(txt.strip()),
                         vi=bool(re.search(r"Virgin\s+Islands", txt)), producer=(d.metadata or {}).get("producer"),
                         creator=(d.metadata or {}).get("creator"))
            except Exception as e:
                log(f"{k} pdf error {e}")
    with lock:
        out[k] = r
        n = len(out)
        if n % 25 == 0:
            json.dump(out, open(IDX, "w", encoding="utf8"), indent=0)
    log(f"{n} {k} texts={body} vi={r['vi']} cif={dates[:1]} {t[:60]}")


with ThreadPoolExecutor(5) as ex:
    for k, t in items.items():
        if k in out:
            continue
        ex.submit(one, k, t)
json.dump(out, open(IDX, "w", encoding="utf8"), indent=0)
log(f"DONE: {len(out)} indexed, {sum(1 for r in out.values() if r['vi'])} name the Virgin Islands")
