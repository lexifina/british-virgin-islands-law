# Structure

How the law of the British Virgin Islands is laid out in this repository. Folders are by type, then by year; no folder holds more than 1,000 entries.

| Folder | What it holds | One folder per | Files |
| --- | --- | --- | --- |
| `constitution/` | The Virgin Islands Constitution Order 2007 (SI 2007/1678), with the Constitution in force, section by section | - | `sec-NNN.md`, `sched-N.md` |
| `orders-in-council/<year>/<NNNN>-<slug>/` | Orders in Council made for the Virgin Islands (earlier Constitutions and their amendments, the courts, merchant shipping, copyright and others), and Orders that extend to it among the Overseas Territories, the Caribbean Territories, the West Indies or the Leeward Islands (sanctions, extradition, air navigation and others), as made, by the year and number of the UK statutory instrument | Order | `front-matter.md`, `article-NNN.md`, `schedule-NN.md`, `signature.md` |
| `acts/<year>/<NNN>-<slug>/` | Acts and Ordinances of the Virgin Islands legislature as enacted, by year and number | Act or Ordinance | `front-matter.md`, `section-NNN.md`, `schedule-NN.md` |
| `subsidiary/<year>/<NNN>-<slug>/` | Subsidiary legislation (regulations, rules, orders, notices) as made, by year and S.I. or S.R.O. number | instrument | as for Acts |
| `practice-directions/<year>/<NN>-<slug>/` | Practice directions of the Eastern Caribbean Supreme Court that apply in the Virgin Islands, by the year they take effect and their number where they have one | direction | `front-matter.md`, `section-NNN.md` or `text.md` |
| `legal-system/` | Facts about the legal system from Wikidata (not law) | - | - |
| `data/` | Tables about the record (`held.json`: instruments not taken, and why) | - | - |
| `tools/` | The scripts that fetch the sources and write this history | - | - |

`<NNN>` is the number of the Act or instrument, zero-padded; it is left out when the source gives none. `<slug>` is the short title in lower case with hyphens. Section files are numbered `section-001.md`, `section-002a.md`; when the text gives no numbering to split on, the instrument is one file, `text.md`.

## Commits

One commit per version: an Act as enacted, an instrument as made, or a new version of the Constitution. Each is dated noon America/Tortola (UTC-4) on the day it came into force; before 1970, which git cannot store, the commit is stamped 1 January 1970 and the real day is in the subject and the `In-force:` trailer. Each carries:

- `In-force:` the day, as `YYYY-MM-DD`;
- `In-force-basis:` where the day comes from (the coming-into-force day legislation.gov.uk records, a commencement day stated in the text, IP completion day for Orders that come into force on it, the day of publication in the Gazette printed in the text, the Governor's assent, the day a practice direction takes effect or is dated, or the date of the text FAOLEX records);
- `Text-source:` legislation.gov.uk XML, or the PDF text layer as served (`publisher OCR` where that layer was made from page scans; no OCR is run here);
- `Source:` the file the text was read from; `Source-status: secondary copy (...)` on texts that are not from an official publisher.

The author of each commit is the law (`SI 2015/1767`, `No. 12 of 1985`). An instrument with no reliable in-force day is held, not dated by the day it was read.
