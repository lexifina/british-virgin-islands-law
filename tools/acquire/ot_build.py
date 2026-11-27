"""Append UK Orders in Council (and UK Acts) that extend to the Virgin Islands among other Overseas Territories to the
british-virgin-islands-law repository, one commit per instrument as made, on main (git fast-import).

python -I tools/ot_build.py <repo> [--dry]
Input: leg/ot_index.json from tools/ot_fetch.py. An instrument is taken when its text names the Virgin Islands (the
territories it extends to are listed in it), or when it amends an Order taken here by its title (an amendment to an
Order that extends to the Virgin Islands). Dating as vg_build.py: the coming-into-force day legislation.gov.uk records,
else a commencement day stated in the text; otherwise held (data/held.json). Pre-1970: stamped 1970-01-01."""
import json, os, re, sys, subprocess, datetime
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vg_build as V  # noqa: E402
P = V.P
HELD = []
TITLED = re.compile(r"(?i)overseas territor|caribbean|west indies|associated states|dependent territor|colon|british islands|virgin islands|leeward")
EXTENT = re.compile(r"(?i)(?:extends?|appl(?:y|ies)|has effect)\s+(?:only\s+)?(?:to|in)\s+(?:the\s+)?[^.;]{0,300}?\bVirgin Islands|TO WHICH TH(?:IS|E) (?:[A-Z() ]{0,60})?ORDER EXTENDS[^.]{0,300}British Virgin Islands|Territories to which (?:this|the) Order (?:extends|applies)[^.]{0,400}Virgin Islands")


def base_title(t):
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(?i)\s*\((?:No\.\s*\d+\s*)?\)", "", t)
    t = re.sub(r"(?i)\s*\((?:Amendment|Revocation|Amendment and Revocation|Amendments?)[^)]*\)", "", t)
    t = re.sub(r"(?i)\s*(?:Order in Council|Order|Act)\s*,?\s*(?:19|20)\d\d.*$", "", t)
    return re.sub(r"(?i)^the\s+", "", t).strip().lower()


def rows(have, used):
    idx = json.load(open(os.path.join(ROOT, "leg", "ot_index.json"), encoding="utf8"))
    vi_bases = {base_title(r["title"]) for r in idx.values() if r.get("vi")}
    out = []
    for key, r in sorted(idx.items()):
        parts = key.split("/"); typ = parts[0]
        if not (parts[1].isdigit() and parts[-1].isdigit()):
            if not r.get("made"):
                HELD.append((f"https://www.legislation.gov.uk/{key}", r["title"], "regnal-year citation with no enactment date recorded")); continue
            y, n = int(r["made"][:4]), int(parts[-1])
        else:
            y, n = int(parts[1]), int(parts[-1])
        title = re.sub(r"\s+", " ", r["title"]).replace("(Amendment)Order", "(Amendment) Order").strip()
        title = title.replace("â€™", "'").replace("’", "'")
        ver = r.get("ver", "made")
        src = f"https://www.legislation.gov.uk/{key}/{ver}"
        if src in have:
            continue
        amend = bool(re.search(r"(?i)\((?:[^)]*\b)?(?:Amendment|Revocation)", title))
        why_vi = None
        if r.get("vi"):
            why_vi = "its text names the Virgin Islands among the territories it extends to"
        elif amend and base_title(title) in vi_bases:
            why_vi = "it amends an Order whose text names the Virgin Islands among the territories it extends to"
        if not why_vi:
            continue
        if not TITLED.search(title):
            # found by a full-text search only: take it only when it says it extends to the Virgin Islands
            raw = ""
            fx = os.path.join(ROOT, "leg", "ot", key.replace("/", "_") + ".xml")
            if os.path.exists(fx):
                raw = re.sub(r"<[^>]+>", " ", open(fx, encoding="utf8", errors="replace").read())
                raw = re.sub(r"\s+", " ", raw)
            if not EXTENT.search(raw):
                continue
            why_vi = "it states that it extends to the Virgin Islands"
        if re.search(r"(?i)\b(?:tax|taxes|double taxation)\b", title):
            continue
        fn = os.path.join(ROOT, "leg", "ot", key.replace("/", "_") + ".xml")
        d, basis = None, None
        if r["cif"]:
            d = min(datetime.date.fromisoformat(x) for x in r["cif"])
            basis = "coming-into-force day legislation.gov.uk records" + \
                    (" (the earliest of the days it records)" if len(set(r["cif"])) > 1 else "")
        if r["texts"] > 0:
            try:
                files = V.lguk_files(ET.parse(fn).getroot())
            except Exception as e:
                HELD.append((src, title, f"XML could not be read ({e.__class__.__name__})")); continue
            tsrc = f"legislation.gov.uk XML (CLML), as {ver}"
            body = re.sub(r"\s+", " ", " ".join(t for _, t in files))
            if d is None:
                d = P.find(r"(?:come|comes)\s+into\s+(?:force|operation)\s+on\s+(?:the\s+)?" + P.DAY, body, 20000)
                basis = "commencement day stated in the text" if d else None
            if d is None and re.search(r"(?i)comes? into force (?:on|immediately after) IP completion day", body):
                d = datetime.date(2020, 12, 31)
                basis = ("comes into force on (or immediately after) IP completion day, which section 39(1) of the European Union "
                         "(Withdrawal Agreement) Act 2020 defines as 31 December 2020 at 11.00 p.m.")
        else:
            if not r.get("chars"):
                HELD.append((src, title, "legislation.gov.uk serves page scans only, with no text layer (not OCRed)")); continue
            text, npages, meta, nrep = P.clean_pdf_text(r["pdf_file"])
            files = P.split_sections(text) or [("text.md", text)]
            files = [(f.replace("section-", "article-"), t) for f, t in files]
            tsrc = "publisher OCR (legislation.gov.uk's text layer over its page scans, as served; no OCR was run here)"
            if d is None:
                d = P.find(r"(?:come|comes)\s+into\s+(?:force|operation)\s+on\s+(?:the\s+)?" + P.DAY, text, 20000)
                basis = "commencement day stated in the text" if d else None
        if d is None:
            HELD.append((src, title, "no coming-into-force day recorded and none stated in the text (by proclamation or notice)")); continue
        if d > V.TODAY:
            HELD.append((src, title, f"comes into force {d}, after today")); continue
        if typ == "ukpga":
            folder = f"uk-acts/{y}/{n:03d}-{V.slug(re.sub(r'(?i)^the\s+', '', title))}"
            files = [(f.replace("article-", "section-"), t.replace("# Article", "# Section", 1)) for f, t in files]
            author, kind, what = f"{y} c. {n}", "enactment", "an Act of the UK Parliament that extends to the Virgin Islands"
            ref = f"{y} c. {n}"
        else:
            folder = f"orders-in-council/{y}/{n:04d}-{V.slug(re.sub(r'(?i)^the\s+', '', title))}"
            author, kind, what = f"SI {y}/{n}", "instrument", "an Order in Council that extends to the Virgin Islands among other Overseas Territories"
            ref = f"SI {y}/{n}"
        base, k = folder, 2
        while folder in used:
            folder = f"{base}-{k}"; k += 1
        used.add(folder)
        stamp = d.isoformat()
        out.append(dict(date=d, folder=folder, files=files, extra=[], author=author,
                        email=f"{typ}-{y}-{n}@legislation.gov.uk.invalid", kind=kind,
                        subject=f"{title} ({ref}): as {ver}, in force {stamp}",
                        lines=[f"{title} ({ref}), {what}, as legislation.gov.uk publishes it as {ver}. Taken because {why_vi}.",
                               f"{len(files)} files: the front matter, one per article and each schedule." if len(files) > 1 else "One file."],
                        trailers=[("In-force", stamp), ("In-force-basis", basis), ("Text-source", tsrc),
                                  ("Source", src), ("Licence", "Open Government Licence v3.0")]))
    return out


def commit(repo, rws):
    parent = subprocess.run(["git", "-C", repo, "rev-parse", "main"], capture_output=True, text=True).stdout.strip()
    p = subprocess.Popen(["git", "-C", repo, "fast-import", "--quiet", "--done"], stdin=subprocess.PIPE)
    w = p.stdin

    def data(b):
        w.write(f"data {len(b)}\n".encode()); w.write(b); w.write(b"\n")
    for seq, r in enumerate(rws):
        msg = r["subject"] + "\n\n" + "\n".join(r["lines"]) + "\n\n" + f"Kind: {r['kind']}\n" + \
            "".join(f"{k}: {v}\n" for k, v in r["trailers"])
        when = V.git_when(r["date"])
        w.write(b"commit refs/heads/main\n")
        w.write(f"author {r['author']} <{r['email']}> {when}\ncommitter Lexifina <{V.EMAIL}> {when}\n".encode("utf-8"))
        data(msg.encode("utf-8"))
        if seq == 0:
            w.write(f"from {parent}\n".encode())
        for name, txt in r["files"]:
            w.write(f"M 100644 inline {r['folder']}/{name}\n".encode("utf-8")); data((txt.strip() + "\n").encode("utf-8"))
        for path, txt in r["extra"]:
            w.write(f"M 100644 inline {path}\n".encode("utf-8")); data((txt.strip() + "\n").encode("utf-8"))
        w.write(b"\n")
    w.write(b"done\n"); w.close(); p.wait()
    return p.returncode


def main():
    repo = sys.argv[1]
    have = V.done_sources(repo)
    ls = subprocess.run(["git", "-C", repo, "ls-tree", "-d", "--name-only", "-r", "main"], capture_output=True, text=True).stdout
    used = set(ls.split())
    rws = rows(have, used)
    rws.sort(key=lambda r: (r["date"], r["folder"]))
    hp = os.path.join(ROOT, "held_ot.json")
    json.dump(HELD, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--dry" in sys.argv:
        for r in rws:
            print(r["date"], r["folder"], len(r["files"]), r["trailers"][1][1][:40])
        print(len(rws), "rows;", len(HELD), "held")
        return
    if not rws:
        print("nothing new"); return
    rc = commit(repo, rws)
    print(f"committed {len(rws)}; held {len(HELD)}; fast-import rc {rc}")


if __name__ == "__main__":
    main()
