"""Fetch Virgin Islands Acts and statutory instruments that a government agency's WordPress site publishes as PDFs
(listed by the site's public REST API, media of type application/pdf). Only files whose names are Acts, S.I.s, Orders,
Regulations or Rules are taken; unofficial consolidations, guidance, forms and reports are left out.

python -I tools/wp_fetch.py <site> <tag>     e.g.  https://bviita.vg ita
Writes leg/wp_<tag>/*.pdf and leg/wp_<tag>.json. Paced by tools/net.py; stops on 403 or a challenge page."""
import json, os, re, sys, time, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import net  # noqa: E402

site, tag = sys.argv[1].rstrip("/"), sys.argv[2]
SEARCH = [a for a in sys.argv[3:] if not a.startswith("--only=")] or [None]
ONLY = next((re.compile(a[7:], re.I) for a in sys.argv[3:] if a.startswith("--only=")), None)
D = os.path.join(ROOT, "leg", "wp_" + tag); os.makedirs(D, exist_ok=True)
OUT = os.path.join(ROOT, "leg", f"wp_{tag}.json")
LOG = os.path.join(ROOT, "progress.log")
LEGAL = re.compile(r"(?i)(?:\bAct\b|\bS\.?\s?I\.?\b|\bOrder\b|Regulations|\bRules\b|Ordinance|Code\b)")
SKIP = re.compile(r"(?i)unofficial|consolidat|guidance|guide|form\b|report|presentation|list of|jurisdictions|leaflet|"
                  r"policy|procedure|template|faq|notice of|draft|bill\b|consultation|agreement|model|instruction|"
                  r"brochure|newsletter|press|speech|annual|manual|minutes|application")


def log(m):
    with open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + f"wp {tag} " + m + "\n")


net.set_logger(log)
media = []
for sq in SEARCH:
  pg = 1
  while True:
    q = f"&search={urllib.parse.quote(sq)}" if sq else ""
    st, b, h = net.fetch(f"{site}/wp-json/wp/v2/media?mime_type=application/pdf&per_page=100&page={pg}{q}")
    if net.blocked(st, b):
        log(f"STOP: HTTP {st} listing"); sys.exit(2)
    if st != 200:
        break
    batch = json.loads(b)
    media += batch
    if len(batch) < 100:
        break
    pg += 1
out = json.load(open(OUT, encoding="utf8")) if os.path.exists(OUT) else {}
seen_names = set()
for m in media:
    u = m["source_url"]
    name = os.path.basename(u)
    title = re.sub(r"<[^>]+>", "", m.get("title", {}).get("rendered", "")) or name
    key = re.sub(r"-\d+(?=\.pdf$)", "", name.lower())
    if ONLY:
        if not ONLY.search(name) or re.search(r"(?i)forms|consultation|draft|\blist\b|sitting|hearing", name):
            continue
    elif not LEGAL.search(name + " " + title) or SKIP.search(name + " " + title):
        continue
    if key in seen_names:
        continue
    seen_names.add(key)
    fn = os.path.join(D, name)
    if not os.path.exists(fn):
        st, b, h = net.fetch(u)
        if net.blocked(st, b):
            log(f"STOP: HTTP {st} at {u}"); break
        if st != 200:
            log(f"{u} HTTP {st}"); continue
        open(fn, "wb").write(b)
    try:
        import pymupdf
        d = pymupdf.open(fn)
        ch = sum(len(p.get_text().strip()) for p in d)
        out[u] = dict(file=os.path.relpath(fn, ROOT), title=title, name=name, uploaded=m["date"][:10], pages=d.page_count,
                      chars=ch, producer=(d.metadata or {}).get("producer"), creator=(d.metadata or {}).get("creator"))
        log(f"{name} {d.page_count}p {ch}ch")
    except Exception as e:
        log(f"{name} pdf error {e}")
json.dump(out, open(OUT, "w", encoding="utf8"), indent=1)
log(f"DONE {len(out)} of {len(media)} media")
