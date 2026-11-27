"""Append British Virgin Islands law to the british-virgin-islands-law repository as git fast-import commits on main.

python -I tools/vg_build.py <repo> [--dry]
Sources:
  1. legislation.gov.uk: Orders in Council made for the Virgin Islands (CLML XML as made, or for older Orders the
     PDF text layer legislation.gov.uk serves over its scans). Open Government Licence v3.0. -> orders-in-council/
  2. FAOLEX (FAO Legal Office): copies of Virgin Islands Acts, Ordinances and subsidiary legislation, PDF text layers
     (mostly FAO's own text layer over page scans). Secondary copies. -> acts/ and subsidiary/
Layout (STRUCTURE.md): <type>/<year>/<number>-<slug>/, one file per article or section. One commit per instrument as
made, noon America/Tortola on its in-force day; before 1970 the commit is stamped 1970-01-01 and the real day is in the
subject and In-force. No reliable day: held (held.json). Instruments already on main (Source trailer) are skipped."""
import json, os, re, subprocess, sys, datetime, collections
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pdftext as P  # noqa: E402  (section splitting and PDF text cleaning, shared with the Saint Lucia lane)

TODAY = datetime.date(2026, 11, 27)
EMAIL = "british-virgin-islands-law@lexifina.com"
HELD = []
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
P.HEAD = re.compile(r"^(?:VIRGIN ISLANDS|\d{1,4}|[-–—. ]*\d{1,4}[-–—. ]*)$", re.I)
# UK instruments that are not Virgin Islands law (UK-side tax agreements): left out
NOT_VG = re.compile(r"(?i)tax")
# legislation.gov.uk XML for these is the text as made; their commencement is by proclamation, not recorded there
LGUK_SKIP_REASON = "comes into force on a day the Governor appoints by proclamation; the day is not recorded in the source"


def slug(s, n=60):
    return P.slug(s, n)


def tx(el):
    """Plain text of a CLML element, footnote references dropped."""
    out = []

    def walk(e):
        tag = e.tag.replace(NS, "")
        if tag in ("FootnoteRef", "CommentaryRef"):
            if e.tail:
                out.append(e.tail)
            return
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
        if e.tail:
            out.append(e.tail)
    walk(el)
    return re.sub(r"\s+", " ", "".join(out)).strip()


BLOCKS = {"Text", "Title", "Pnumber"}


def render(el, depth=0):
    """CLML provision to Markdown-ish lines: numbered paragraphs on their own lines, amended text quoted."""
    lines = []

    def walk(e, quote):
        tag = e.tag.replace(NS, "")
        if tag in ("Footnotes", "Commentaries", "Versions"):
            return
        if tag == "BlockAmendment":
            for c in e:
                walk(c, quote + "> ")
            return
        if tag in ("P2", "P3", "P4", "P5", "P1", "P"):
            num = e.find(NS + "Pnumber")
            first = True
            for c in e:
                ct = c.tag.replace(NS, "")
                if ct == "Pnumber":
                    continue
                if ct == "Title":
                    lines.append(quote + tx(c)); continue
                start = len(lines)
                walk(c, quote)
                if first and num is not None and len(lines) > start:
                    n = tx(num)
                    lab = f"{n}." if tag == "P1" else f"({n})"
                    lines[start] = re.sub(r"^((?:> )*)", lambda m: m.group(1) + lab + " ", lines[start], count=1)
                first = False
            if num is not None and first:
                lines.append(quote + (f"{tx(num)}." if tag == "P1" else f"({tx(num)})"))
            return
        if tag in ("Text", "Title", "AppendText"):
            t = tx(e)
            if t:
                if tag == "AppendText" and lines:
                    lines[-1] += t
                else:
                    lines.append(quote + t)
            return
        if tag in ("Tabular", "Table"):
            for row in e.iter(NS.replace("legislation", "") if False else "{http://www.w3.org/1999/xhtml}tr"):
                cells = [re.sub(r"\s+", " ", "".join(c.itertext())).strip() for c in row]
                lines.append(quote + "| " + " | ".join(cells) + " |")
            return
        for c in e:
            walk(c, quote)
    walk(el, "")
    return "\n\n".join(x for x in lines if x.strip())


def lguk_files(root):
    body = root.find(f".//{NS}Body")
    files = []
    pre = root.find(f".//{NS}PrimaryPrelims") or root.find(f".//{NS}SecondaryPrelims")
    if pre is not None:
        t = render(pre)
        if t:
            files.append(("front-matter.md", t))
    for grp in body:
        tag = grp.tag.replace(NS, "")
        if tag in ("SignedSection",):
            files.append(("signature.md", "\n".join(x for x in (tx(c) for c in grp.iter(f"{NS}PersonName")) if x) or tx(grp)))
            continue
        items = [grp] if tag == "P1" else list(grp.iter(f"{NS}P1"))
        if tag == "P1group":
            items = [c for c in grp if c.tag == NS + "P1"]
        elif tag in ("Part", "Chapter", "Pblock"):
            items = [c for c in grp.iter(NS + "P1") if not any(a.tag == NS + "BlockAmendment" for a in ancestors(grp, c))]
        title = grp.find(NS + "Title") if tag == "P1group" else None
        for p1 in items:
            num = tx(p1.find(NS + "Pnumber")) if p1.find(NS + "Pnumber") is not None else str(len(files))
            head = f"# Article {num}" + (f": {tx(title)}" if title is not None and len(items) == 1 else "")
            m = re.match(r"(\d+)([A-Z]*)", num)
            name = f"article-{int(m.group(1)):03d}{m.group(2).lower()}.md" if m else f"article-{slug(num)}.md"
            files.append((name, head + "\n\n" + render(p1)))
    for j, sc in enumerate(root.iter(f"{NS}Schedule")):
        num = sc.find(NS + "Number"); ti = sc.find(NS + "TitleBlock")
        head = "# " + " ".join(x for x in (tx(num) if num is not None else f"Schedule {j + 1}",
                                           tx(ti) if ti is not None else "") if x)
        files.append((f"schedule-{j + 1:02d}.md", head + "\n\n" + render(sc.find(NS + "ScheduleBody") if sc.find(NS + "ScheduleBody") is not None else sc)))
    seen, out = collections.Counter(), []
    for n, t in files:
        seen[n] += 1
        out.append((n if seen[n] == 1 else n.replace(".md", f"-{seen[n]}.md"), t))
    return out


def ancestors(top, node):
    parent = {c: p for p in top.iter() for c in p}
    out = []
    while node in parent:
        node = parent[node]; out.append(node)
    return out


def git_when(d):
    if d.year < 1970:
        return "43200 -0400"
    t = int(datetime.datetime(d.year, d.month, d.day, 16, 0, tzinfo=datetime.timezone.utc).timestamp())
    return f"{t} -0400"


def done_sources(repo):
    r = subprocess.run(["git", "-C", repo, "log", "--format=%(trailers:key=Source,valueonly,separator=%x0A)", "main"],
                       capture_output=True, text=True, encoding="utf-8")
    return {x.strip() for x in r.stdout.split("\n") if x.strip()}


def lguk_rows(have, used):
    idx = json.load(open(os.path.join(ROOT, "leg", "lguk_index.json"), encoding="utf8"))
    rows = []
    for key, r in idx.items():
        y, n = int(key.split("/")[1]), int(key.split("/")[2])
        src = f"https://www.legislation.gov.uk/{key}/made"
        title = re.sub(r"\s+", " ", r["title"]).replace("(Amendment)Order", "(Amendment) Order").strip()
        if NOT_VG.search(title):
            continue
        if src in have or key == "uksi/2007/1678":
            continue
        fn = os.path.join(ROOT, "leg", "lguk", key.replace("/", "_") + ".xml")
        d, basis = None, None
        if r["cif"]:
            d = min(datetime.date.fromisoformat(x) for x in r["cif"])
            basis = "coming-into-force day legislation.gov.uk records for the Order" + \
                    (" (the earliest of the days it records)" if len(set(r["cif"])) > 1 else "")
        if r["texts"] > 0:
            root = ET.parse(fn).getroot()
            files = lguk_files(root)
            tsrc = "legislation.gov.uk XML (CLML), the Order as made"
            if d is None:
                body = re.sub(r"\s+", " ", " ".join(t for _, t in files))
                d = P.find(r"(?:come|comes)\s+into\s+(?:force|operation)\s+on\s+(?:the\s+)?" + P.DAY, body, 20000)
                basis = "commencement day stated in the Order" if d else None
        else:
            if not r.get("chars"):
                HELD.append((src, title, "legislation.gov.uk serves page scans only, with no text layer (not OCRed)")); continue
            text, npages, meta, nrep = P.clean_pdf_text(r["pdf_file"])
            files = P.split_sections(text) or [("text.md", text)]
            files = [(f.replace("section-", "article-"), t) for f, t in files]
            tsrc = "publisher OCR (legislation.gov.uk's text layer over its page scans, as served; no OCR was run here)"
            if d is None:
                d = P.find(r"(?:come|comes)\s+into\s+(?:force|operation)\s+on\s+(?:the\s+)?" + P.DAY, text, 20000)
                basis = "commencement day stated in the Order" if d else None
            if d and re.search(r"(?i)such\s+(?:day|date)s?[^.;]{0,160}?proclamation", text[:20000]):
                basis += ("; this is the first commencement day: other provisions come into operation on a day appointed"
                          " by proclamation, which is not recorded here")
        if d is None:
            HELD.append((src, title, LGUK_SKIP_REASON)); continue
        folder = f"orders-in-council/{y}/{n:04d}-{slug(re.sub(r'(?i)^the\s+', '', title))}"
        used.add(folder)
        extra = []
        if key == "uksi/2015/1767":
            # inserts section 52A into the Constitution: the Constitution's own files get the new section the same day
            s52a = [t for f, t in files if f.startswith("article-002")][0]
            body = s52a.split("> ", 1)[1] if "> " in s52a else s52a
            q = "\n".join(re.sub(r"^> ?", "", ln) for ln in s52a.split("\n") if ln.startswith(">"))
            q = re.sub(r"^52A\.\s*", "", q.strip())
            q = re.sub(r"\.\.\s*$", ".", q)
            extra = [("constitution/sec-052a.md", "# Section 52A: Junior Ministers\n" + "\n".join(x for x in q.split("\n") if x.strip()))]
        author = f"SI {y}/{n}"
        rows.append(dict(date=d, folder=folder, files=files, extra=extra, author=author,
                         email=f"uksi-{y}-{n}@legislation.gov.uk.invalid", kind="instrument",
                         subject=f"{title} (SI {y}/{n}): as made, in force {d.isoformat()}",
                         lines=[f"{title} (SI {y}/{n}), an Order in Council made for the Virgin Islands, as legislation.gov.uk "
                                f"publishes it as made.",
                                (f"{len(files)} files: one per article and each schedule." if len(files) > 1 else "One file.") +
                                (" It inserts section 52A (Junior Ministers) into the Constitution; constitution/sec-052a.md "
                                 "carries the new section from the same day." if extra else "")],
                         trailers=[("In-force", d.isoformat()), ("In-force-basis", basis), ("Text-source", tsrc),
                                   ("Source", src), ("Licence", "Open Government Licence v3.0")]))
    return rows


FA_KIND = {"Legislation": "acts", "Regulation": "subsidiary", "Constitution": "constitution", "Miscellaneous": None,
           "Policy": None}


def fa_number(title):
    """Number and year of an Act or instrument from its title ("No. 12 of 1985", "S.I. No. 27 of 2008"); chapter
    numbers of the revised edition (Cap. 297) are not instrument numbers and are not used."""
    m = re.search(r"(?i)\b(?:No\.?|S\.\s?I\.?(?:\s*No\.?)?|S\.R\.O\.?)\s*(\d{1,3})\s*(?:of\s*|/)?((?:19|20)\d\d)?", title)
    return (int(m.group(1)), int(m.group(2)) if m.group(2) else None) if m else (None, None)


def faolex_rows(have, used):
    fp = os.path.join(ROOT, "leg", "faolex.json")
    got = json.load(open(fp, encoding="utf8"))
    rows = []
    for rec_url, r in got.items():
        doc = r.get("doc") or {}
        title = re.sub(r"\s+", " ", doc.get("title_of_text") or r["title"]).strip().rstrip(".")
        types = [t["name"] for t in doc.get("type_of_text") or []]
        if re.search(r"(?i)constitution", title):
            HELD.append((rec_url, title, "the Constitution Orders are taken from legislation.gov.uk (official UK text), not this copy")); continue
        top = next((FA_KIND.get(t) for t in types if t in FA_KIND), "acts")
        if top is None:
            HELD.append((rec_url, title, f"not legislation ({', '.join(types)})")); continue
        if re.search(r"(?i)\b(order|rules|regulations|notice|proclamation)\b", title) and not re.search(r"(?i)\b(act|ordinance)\b", title):
            top = "subsidiary"
        if not r.get("file"):
            HELD.append((rec_url, title, f"no PDF fetched (HTTP {r.get('pdf_status')})")); continue
        src = r["pdf"]
        if src in have:
            continue
        pages = max(1, r.get("pages") or 1)
        if (r.get("chars") or 0) < 60 * pages:
            HELD.append((rec_url, title, f"no text layer ({r.get('pages')} pages): page scans, not OCRed")); continue
        text, npages, meta, nrep = P.clean_pdf_text(os.path.join(ROOT, r["file"]))
        ocr = bool(P.OCR_META.search(meta))
        tsrc = ("publisher OCR (FAOLEX's text layer over page scans, as served; no OCR was run here)" if ocr
                else "PDF text layer (FAOLEX copy)")
        dot = doc.get("date_of_text") or ""
        yr = int(dot[:4]) if dot[:4].isdigit() else None
        d, basis = P.dating(text, yr, top == "acts")
        if basis and basis != "commencement day stated in the text":
            d = None
        if d is None and doc.get("entry_into_force"):
            try:
                d = datetime.date.fromisoformat(doc["entry_into_force"][:10]); basis = "entry-into-force day FAOLEX records"
            except ValueError:
                d = None
        if d is None and dot and not doc.get("has_partial_date_of_text"):
            d = datetime.date.fromisoformat(dot[:10])
            basis = "date of the text FAOLEX records (the day it was made, assented to or published; no commencement day found in the text)"
        if d is None or d > TODAY:
            HELD.append((rec_url, title, "no reliable day: FAOLEX records only a partial date and the text states none")); continue
        num, ny = fa_number(title)
        ty = re.findall(r"\b((?:18|19|20)\d\d)\b", title)
        if ty and not any(-1 <= d.year - int(x) <= 2 for x in ty):
            HELD.append((rec_url, title, f"FAOLEX's date of text ({d}) does not match the year in the title")); continue
        y = ny or yr or d.year
        short = re.sub(r"(?i)\s*\((?:No\.?|S\.\s?I\.?|S\.R\.O\.?|Act No\.?)[^)]*\)\s*$", "", title)
        short = re.sub(r"(?i),?\s*(?:Chapter|Cap\.?)\s*\d+.*$", "", short).strip(" ,")
        folder = f"{top}/{y}/" + (f"{num:03d}-" if num else "") + slug(re.sub(r"(?i)^the\s+", "", short))
        base, k = folder, 2
        while folder in used:
            folder = f"{base}-{k}"; k += 1
        used.add(folder)
        files = P.split_sections(text) or [("text.md", text)]
        author = (f"No. {num} of {ny}" if num and ny else short)
        rows.append(dict(date=d, folder=folder, files=files, extra=[], author=author,
                         email=f"{slug(short, 40)}@faolex.fao.org.invalid",
                         kind="enactment" if top == "acts" else "instrument",
                         subject=f"{short}: as {'enacted' if top == 'acts' else 'made'}, in force {d.isoformat()}",
                         lines=[f"{title}, as the FAO Legal Office (FAOLEX) holds it: a secondary copy of the Virgin Islands text.",
                                f"{npages} pages. The text is the PDF's text layer as served" +
                                (" (a layer made from page scans, with its recognition errors)." if ocr else "."),
                                "One file: no section numbering was found to split on." if len(files) == 1 else
                                f"{len(files)} files: the front matter, one per section and each schedule."],
                         trailers=[("In-force", d.isoformat()), ("In-force-basis", basis), ("Text-source", tsrc),
                                   ("Source-status", f"secondary copy (FAOLEX, {rec_url})"), ("Source", src)]))
    return rows


def main():
    repo = sys.argv[1]
    have = done_sources(repo)
    ls = subprocess.run(["git", "-C", repo, "ls-tree", "-d", "--name-only", "-r", "main"], capture_output=True, text=True).stdout
    used = set(ls.split())
    rows = lguk_rows(have, used) + faolex_rows(have, used)
    rows.sort(key=lambda r: (r["date"], r["folder"]))
    json.dump(HELD, open(os.path.join(ROOT, "held.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--dry" in sys.argv:
        for r in rows:
            print(r["date"], r["folder"], len(r["files"]), r["trailers"][1][1][:50])
        print(len(rows), "rows;", len(HELD), "held")
        for h in HELD:
            print("HELD", h[1][:70], "|", h[2][:80])
        return
    if not rows:
        print("nothing new"); return
    parent = subprocess.run(["git", "-C", repo, "rev-parse", "main"], capture_output=True, text=True).stdout.strip()
    p = subprocess.Popen(["git", "-C", repo, "fast-import", "--quiet", "--done"], stdin=subprocess.PIPE)
    w = p.stdin

    def data(b):
        w.write(f"data {len(b)}\n".encode()); w.write(b); w.write(b"\n")
    for seq, r in enumerate(rows):
        subj = r["subject"]
        msg = subj + "\n\n" + "\n".join(r["lines"]) + "\n\n" + f"Kind: {r['kind']}\n" + \
            "".join(f"{k}: {v}\n" for k, v in r["trailers"])
        when = git_when(r["date"])
        w.write(b"commit refs/heads/main\n")
        w.write(f"author {r['author']} <{r['email']}> {when}\ncommitter Lexifina <{EMAIL}> {when}\n".encode("utf-8"))
        data(msg.encode("utf-8"))
        if seq == 0:
            w.write(f"from {parent}\n".encode())
        for name, txt in r["files"]:
            w.write(f"M 100644 inline {r['folder']}/{name}\n".encode("utf-8")); data((txt.strip() + "\n").encode("utf-8"))
        for path, txt in r["extra"]:
            w.write(f"M 100644 inline {path}\n".encode("utf-8")); data((txt.strip() + "\n").encode("utf-8"))
        w.write(b"\n")
    w.write(b"done\n"); w.close(); p.wait()
    print(f"committed {len(rows)}; held {len(HELD)}; fast-import rc {p.returncode}")


if __name__ == "__main__":
    main()
