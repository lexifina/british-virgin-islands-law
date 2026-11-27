"""Append Virgin Islands Acts and statutory instruments published as PDFs by government agencies (leg/wp_<tag>.json from
tools/wp_fetch.py) to the british-virgin-islands-law repository, one commit per instrument as enacted or made.

python -I tools/local_build.py <repo> <tag>[,<tag>...] [--dry]
Revised Editions, unofficial consolidations and copies taken from the Attorney General's site are left out. Dating as
pdftext.dating: a commencement day stated in the text, else the Gazette day, else the Governor's assent day (Acts), else
the day made; none -> held (held_local.json)."""
import json, os, re, sys, subprocess, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vg_build as V  # noqa: E402
import ot_build as O  # noqa: E402
P = V.P
P.TODAY = V.TODAY
HELD = []
SITES = {"ita": ("International Tax Authority of the Virgin Islands", "https://bviita.vg"),
         "ecsc": ("Eastern Caribbean Supreme Court", "https://www.eccourts.org")}


def ident(name, text):
    s = name.replace("-", " ").replace("_", " ")
    isa = bool(re.search(r"(?i)\bS\.?\s?I\.?\b|\bOrder\b|Regulations|\bNotice\b|\bRules\b", s)) and not re.search(r"(?i)\bAct\s+(?:19|20)\d\d\s*(?:No|$)|^Act\b|^No\b", s)
    m = re.search(r"(?i)(?:S\.?\s?I\.?\s*No\.?|No\.?|Act\s*No\.?)\s*(\d{1,3})\s*(?:of\s*)?((?:19|20)\d\d)", s)
    if not m:
        m2 = re.search(r"(?i)(?:STATUTORY INSTRUMENT|No\.)\s*(?:No\.?\s*)?(\d{1,3})\s+of\s+((?:19|20)\d\d)", text[:3000])
        if m2:
            return isa, int(m2.group(1)), int(m2.group(2))
        m3 = re.search(r"(?i)STATUTORY\s+INSTRUMENTS?\s+((?:19|20)\d\d)\s+No\.?\s*(\d{1,3})\b", text[:3000])
        if m3:
            return isa, int(m3.group(2)), int(m3.group(1))
        m4 = re.search(r"(?i)S\.?\s?I\.?\s*No\.?\s*(\d{1,3})\b.*?\b((?:19|20)\d\d)\b", s)
        if m4:
            return isa, int(m4.group(1)), int(m4.group(2))
        return isa, None, None
    return isa, int(m.group(1)), int(m.group(2))


def title_of(name, text):
    t = re.sub(r"\.pdf$", "", name)
    t = re.sub(r"(?i)^(?:BVI|TVI)[-_ ]+", "", t)
    t = re.sub(r"(?i)^(?:G\d+_)?(?:S\.?I\.?|Act)?[-_ ]*No[-_. ]*\d+[-_ ]*(?:of[-_ ]*)?(?:(?:19|20)\d\d)?[-_ ]*", "", t)
    t = re.sub(r"(?i)[-_ ]*No[-_. ]*\d+[-_ ]*of[-_ ]*(?:19|20)\d\d$", "", t)
    t = re.sub(r"[-_]+", " ", t)
    t = re.sub(r"(?<=[a-z])(Amendment|Act)", r" \1", t)
    t = re.sub(r"\s+1$", "", t).strip()
    return t[:1].upper() + t[1:]


def pd_row(u, r, name, text, npages, meta, used, seen):
    """A practice direction of the Eastern Caribbean Supreme Court that applies in the Virgin Islands (the Court's own
    or one issued for the Territory)."""
    if re.search(r"(?i)(?:^|[-_])(?:SLU|SVG|DOM|GDA|ANU|AXA|SKB|SKN|MNI|MONTS|GND|MON|ANT)(?:[-_.]|$)|Dominica|Saint-Lucia|St-Lucia", name) \
            and not re.search(r"(?i)BVI|TVI", name):
        HELD.append((u, name, "practice direction for another Member State or Territory")); return None
    head = re.sub(r"\s+", " ", text[:3000])
    if re.search(r"(?i)\b(?:Saint Lucia|Dominica|Grenada|Saint Vincent|Antigua|Anguilla|Montserrat|Saint Christopher)\b", head[:600]) \
            and not re.search(r"(?i)Virgin Islands", head):
        HELD.append((u, name, "practice direction for another Member State or Territory")); return None
    m = re.search(r"(?i)(?:No\.?\s*)(\d{1,2})\s*(?:of|/)\s*((?:19|20)\d\d)", head)
    num, yr = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    d = P.find(r"(?:takes?|shall\s+take|come[s]?\s+into|shall\s+come\s+into)\s+(?:effect|force|operation)\s+(?:on|from)\s+(?:the\s+)?" + P.DAY, text, 900000)
    basis = "day stated in the practice direction on which it takes effect"
    if d is None:
        d = P.find(r"(?:Dated|Issued|Made)\s*(?:this|on)?\s*(?:the\s+)?" + P.DAY, text, 900000)
        basis = "day the practice direction is dated or issued, as printed in it"
    if d is None or d > V.TODAY or (yr and not -1 <= d.year - yr <= 2):
        HELD.append((u, name, "no day it takes effect or is dated")); return None
    yr = yr or d.year
    t = re.sub(r"\.pdf$", "", name)
    t = re.sub(r"(?i)[-_](?:Final|FINAL)(?:[-_]\d+)?$|[-_]\d$", "", t)
    t = re.sub(r"[-_–]+", " ", t).strip()
    t = re.sub(r"(?i)^ECSC\s+", "", t)
    key = ("pd", V.slug(t)[:40])
    if key in seen:
        return None
    seen.add(key)
    folder = f"practice-directions/{d.year}/" + (f"{num:02d}-" if num else "") + V.slug(t)
    if folder in used:
        return None
    used.add(folder)
    files = P.split_sections(text) or [("text.md", text)]
    ocr = bool(P.OCR_META.search(meta))
    return dict(date=d, folder=folder, files=files, extra=[], author="Eastern Caribbean Supreme Court",
                email="practice-directions@eccourts.org.invalid", kind="practice direction",
                subject=f"{t}: practice direction of the Eastern Caribbean Supreme Court, in effect {d.isoformat()}",
                lines=[f"{t}, a practice direction of the Eastern Caribbean Supreme Court that applies in the Virgin Islands, "
                       f"as the Court publishes it (https://www.eccourts.org).",
                       f"{npages} pages; the PDF's text layer as served" + (" (made from page scans)." if ocr else "."),
                       "One file." if len(files) == 1 else f"{len(files)} files: the front matter and one per numbered paragraph."],
                trailers=[("In-force", d.isoformat()), ("In-force-basis", basis),
                          ("Text-source", "publisher OCR (text layer over page scans, as served; no OCR was run here)" if ocr else "PDF text layer as served"),
                          ("Source", u)])


def rows(have, used, tags):
    out, seen = [], set()
    for tag in tags:
        got = json.load(open(os.path.join(ROOT, "leg", f"wp_{tag}.json"), encoding="utf8"))
        for u, r in sorted(got.items(), key=lambda x: x[1]["name"]):
            name = r["name"]
            if u in have:
                continue
            if re.search(r"(?i)revised|unofficial|statutes.online|ITA.Rules|Notice.made", name):
                HELD.append((u, name, "revised edition, consolidation, administrative rules or a copy from the Attorney General's site")); continue
            if (r.get("chars") or 0) < 60 * max(1, r.get("pages") or 1):
                HELD.append((u, name, f"no text layer ({r.get('pages')} pages): page scans, not OCRed")); continue
            text, npages, meta, nrep = P.clean_pdf_text(os.path.join(ROOT, r["file"]))
            if tag == "ecsc" and (re.search(r"(?i)practice.direction|(?:^|[-_])P[-.]?D[-_ ]", name) or (not re.search(r"(?i)rules", name) and re.search(r"(?i)practice\s+direction", text[:600]))):
                pd = pd_row(u, r, name, text, npages, meta, used, seen)
                if pd:
                    out.append(pd)
                continue
            if tag == "ecsc" and re.search(r"(?i)-v-|\bv\.|judgment|appeal|digest|notice|terms-and-conditions|^\d\d\.\d\d\.\d{4}", name):
                HELD.append((u, name, "a judgment, digest or notice, not legislation")); continue
            if tag == "ecsc" and not (re.search(r"(?i)(?:^|[-_])(?:BVI|TVI)[-_]", name) or re.search(r"VIRGIN\s+ISLANDS", text[:3000])):
                HELD.append((u, name, "court rules not shown to be made for the Virgin Islands")); continue
            isa, num, yr = ident(name, text)
            sub = isa and not re.search(r"(?i)amendment[-_ ]act|[-_ ]act[-_ ]\d{4}$", name.replace(".pdf", ""))
            title = title_of(name, text)
            if num is None or yr is None:
                HELD.append((u, name, "no number and year of the Act or instrument found")); continue
            key = ("s" if sub else "a", num, yr)
            if key in seen:
                continue
            d, basis = P.dating(text, yr, not sub)
            if d is None:
                a = P.find(r"I\s+Assent\W.{0,300}?" + P.DAY, text, 6000)
                if a and -1 <= a.year - yr <= 2:
                    d, basis = a, "day of the Governor's assent printed at the head of the Act (no commencement or Gazette day found)"
            if d is None:
                HELD.append((u, name, "no commencement, Gazette, assent or made day in the text")); continue
            if basis:
                basis = basis.replace("Governor-General", "Governor")
            seen.add(key)
            top = "subsidiary" if sub else "acts"
            folder = f"{top}/{yr}/{num:03d}-{V.slug(title)}"
            if any(f.startswith(f"{top}/{yr}/{num:03d}-") for f in used):
                continue
            used.add(folder)
            files = P.split_sections(text) or [("text.md", text)]
            ocr = bool(P.OCR_META.search(meta))
            site, host = SITES[tag]
            ref = f"{'S.I.' if sub else ''} No. {num} of {yr}".strip()
            out.append(dict(date=d, folder=folder, files=files, extra=[], author=f"{'S.I. ' if sub else ''}No. {num} of {yr}",
                            email=f"{'si' if sub else 'act'}-{num}-{yr}@vg.invalid", kind="instrument" if sub else "enactment",
                            subject=f"{title} ({ref}): as {'made' if sub else 'enacted'}, in force {d.isoformat()}",
                            lines=[f"{title} ({ref}), as the {site} publishes it ({host}).",
                                   f"{npages} pages; the PDF's text layer as served" + (" (made from page scans)." if ocr else "."),
                                   "One file: no section numbering was found to split on." if len(files) == 1 else
                                   f"{len(files)} files: the front matter, one per section and each schedule."],
                            trailers=[("In-force", d.isoformat()), ("In-force-basis", basis),
                                      ("Text-source", "publisher OCR (text layer over page scans, as served; no OCR was run here)" if ocr else "PDF text layer as served"),
                                      ("Source", u)]))
    return out


def main():
    repo, tags = sys.argv[1], sys.argv[2].split(",")
    have = V.done_sources(repo)
    ls = subprocess.run(["git", "-C", repo, "ls-tree", "-d", "--name-only", "-r", "main"], capture_output=True, text=True).stdout
    used = set(ls.split())
    rws = rows(have, used, tags)
    rws.sort(key=lambda r: (r["date"], r["folder"]))
    json.dump(HELD, open(os.path.join(ROOT, "held_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--dry" in sys.argv:
        for r in rws:
            print(r["date"], r["folder"], len(r["files"]), r["trailers"][1][1][:60])
        print(len(rws), "rows;", len(HELD), "held")
        for h in HELD:
            print("HELD", h[1][:70], "|", h[2])
        return
    if not rws:
        print("nothing new"); return
    rc = O.commit(repo, rws)
    print(f"committed {len(rws)}; held {len(HELD)}; fast-import rc {rc}")


if __name__ == "__main__":
    main()
