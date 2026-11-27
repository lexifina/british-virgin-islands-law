"""FAOLEX records for the British Virgin Islands (faolex.fao.org documents sitemap, entries ending -vgb-<year>): each
record page (metadata JSON) and its PDF. Secondary copies; text layer only, no OCR.

python -I tools/faolex_fetch.py probe/faolex_vgb.txt
One request in flight, ~1.2 s apart; backoff on 429/5xx; stops on 403 or a challenge. Writes leg/faolex.json, leg/pdf/."""
import os, sys, re, json, time, hashlib, html as H, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = os.path.join(ROOT, "leg"); PD = os.path.join(L, "pdf"); os.makedirs(PD, exist_ok=True)
LOG = os.path.join(ROOT, "progress.log")
UA = "Mozilla/5.0 (compatible; lexifina-law-archive)"
NOT_LAW = re.compile(r"(?i)policy-framework|management-plan|strategy|adaptation-policy")
delay = 1.2


def log(m):
    with open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "faolex " + m + "\n")


def get(url):
    global delay
    for attempt in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180)
            b = r.read(); st = r.status
        except urllib.error.HTTPError as e:
            st, b = e.code, b""
        except Exception as e:
            st, b = -1, str(e).encode()
        head = b[:3000].lower()
        if st == 403 or b"just a moment" in head or b"captcha" in head or b"cf-challenge" in head:
            log(f"STOP: HTTP {st} or challenge at {url}"); sys.exit(2)
        if st == 429 or st >= 500 or st == -1:
            delay = min(120, delay * 2); log(f"backoff {delay:.0f}s: HTTP {st} {url}"); time.sleep(delay); continue
        time.sleep(delay)
        return st, b
    return st, b


def main():
    recs = [x.strip().lstrip("﻿") for x in open(os.path.join(ROOT, sys.argv[1]), encoding="utf8") if x.strip()]
    fp = os.path.join(L, "faolex.json")
    got = json.load(open(fp, encoding="utf8")) if os.path.exists(fp) else {}
    import pymupdf
    for i, rec_url in enumerate(recs):
        if rec_url in got or NOT_LAW.search(rec_url):
            continue
        st, b = get(rec_url)
        s = b.decode("utf8", "replace")
        m = re.search(r'<script data-prerender type="application/json" id="prerendered-document">(.*?)</script>', s, re.S)
        doc = {}
        if m:
            try:
                doc = json.loads(m.group(1)).get("doc") or {}
            except ValueError:
                doc = {}
        t = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S) or re.search(r"<title>(.*?)</title>", s, re.S)
        title = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t.group(1)))).strip() if t else rec_url.rsplit("/", 1)[-1]
        pdfs = sorted(set(re.findall(r'https?://faolex\.fao\.org/docs/pdf/[A-Za-z0-9_]+\.pdf', s)) |
                      {"https://faolex.fao.org/docs/pdf/" + x for x in re.findall(r'"([A-Za-z]{2,4}\d+[A-Za-z0-9_]*\.pdf)"', s)})
        rec = dict(record=rec_url, title=title, status=st, doc=doc, pdfs=pdfs)
        if pdfs:
            st2, b2 = get(pdfs[0])
            rec["pdf_status"] = st2
            if st2 == 200 and b2[:4] == b"%PDF":
                h = hashlib.sha256(b2).hexdigest(); fn = os.path.join(PD, h[:16] + ".pdf")
                open(fn, "wb").write(b2)
                try:
                    d = pymupdf.open(fn)
                    rec.update(pages=d.page_count, chars=sum(len(p.get_text().strip()) for p in d),
                               producer=(d.metadata or {}).get("producer"), creator=(d.metadata or {}).get("creator"))
                except Exception:
                    rec.update(pages=0, chars=-1)
                rec.update(file="leg/pdf/" + h[:16] + ".pdf", sha256=h, pdf=pdfs[0])
        got[rec_url] = rec
        json.dump(got, open(fp + ".tmp", "w", encoding="utf8"), ensure_ascii=False, indent=0); os.replace(fp + ".tmp", fp)
        log(f"{i + 1}/{len(recs)} {st} {rec.get('pdf_status')} {rec.get('pages')}p {rec.get('chars')}ch {title[:60]}")
    log("DONE faolex")


if __name__ == "__main__":
    main()
