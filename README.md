# British Virgin Islands: law history in git

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="British Virgin Islands law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

The law of the British Virgin Islands as a git history: one file per section, one commit per version on the day it took effect, and the law that made each change as the commit's author. `git blame` names the law behind every line; `git log` lists every change to a section; picking a date gives the text in force that day.

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is the British Virgin Islands' national law, which global-law reads at `british-virgin-islands/national/acts/`.

**What is in it now:** the Virgin Islands Constitution Order 2007 (SI 2007/1678) with the Constitution section by section, and section 52A added in 2015; 334 UK Orders in Council in force in the Virgin Islands, 1953 to 2026: those made for the Virgin Islands alone (the 1967 Constitution, the courts and Privy Council appeals, merchant shipping, copyright) and those that extend to it among the Overseas Territories or the Leeward Islands (sanctions, extradition, air navigation, emergency powers, the courts), from legislation.gov.uk; 142 Acts and Ordinances and 25 subsidiary instruments of the territory, 1873 to 2026 (103 of the Acts as consolidated in the Attorney General's revised editions of 2013, 2020 and 2023, from a third-party copy of those PDFs): fisheries, environment, ports, planning and customs as secondary copies from FAOLEX, the tax co-operation, beneficial ownership and economic substance Acts and instruments as the International Tax Authority publishes them, and the court rules and fees made for the Virgin Islands as the Eastern Caribbean Supreme Court publishes them; and 15 practice directions of the Eastern Caribbean Supreme Court that apply in the Territory. The layout is in [`STRUCTURE.md`](STRUCTURE.md); what is not yet taken, and why, is in [`data/held.json`](data/held.json).

The Order is in `constitution/`, one file per section or schedule: section 1 is the Order's own (citation and commencement), sections 2 to 119 are the Constitution, and `constitution/sec-023.md` is section 23, protection of freedom of expression. `legal-system/` holds the Wikidata facts (courts, legal texts, the state).

The text is in English, as legislation.gov.uk publishes the Order as made.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every change to section 23 of the Constitution | `git log -p --word-diff -- constitution/sec-023.md` |
| Which law wrote each line of section 23? | `git blame constitution/sec-023.md` |
| Every version of the Constitution Order, with the day each took effect | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- constitution ':!constitution/README.md'` |
| Section 23 as in force on 1 January 2026 | `python tools/on.py 2026-01-01 constitution sec-023` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about British Virgin Islands law](https://global-law.lexifina.com/v1/try_claude?country=british-virgin-islands)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=british-virgin-islands)**: the same question in ChatGPT.
- **[Search British Virgin Islands law on our site](https://lexifina.com/law?country=british-virgin-islands&q=freedom+of+expression)**: a search for "freedom of expression", with each provision's text and its versions, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=freedom+of+expression&jurisdiction=british-virgin-islands)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add british-virgin-islands/national/acts
python3 tools/law.py show 2026-01-01 british-virgin-islands/national/acts/constitution/sec-023.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, America/Tortola, on the day the version took effect, and carries it in its `In-force:` trailer:

- for the Order, 15 June 2007: it was made on 13 June 2007, and section 1(2) brings it into force on "the appointed day", the day the Legislative Council was next dissolved, which the Government of the Virgin Islands gives as 15 June 2007. Every section and schedule is dated that day;
- for the Wikidata snapshot, the item's own last change (18 October 2026), as the oldest version available.

The Constitution is credited to the Order (`SI 2007/1678`); the Wikidata snapshot to its publisher, not to a law. The committer is always Lexifina.

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect and on the day before and compares it with the corpus: 2 versions of 2 acts, 0 mismatches.
- Every commit's trailers parse; there are no merge commits, no commit dates that go backwards and none after the build. The results are in [`REPRODUCE.md`](REPRODUCE.md); no second build has been compared yet.
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **Amendments since 2007.** The Constitution carries the 2015 amendment (section 52A); the Interim Amendment Order 2022 (SI 2022/627) never came into force and was revoked in 2026. Earlier amending Orders (1991, 1994, 2000) came into force on days appointed by proclamation, which the source does not record, and are held.
- **Most of the territory's own law.** The Criminal Code, the BVI Business Companies Act, the Labour Code and the other Acts are not here. The Laws of the Virgin Islands (laws.gov.vg), published by the Attorney General's Chambers, state that their official versions are under copyright and need the Chambers' permission to reproduce, which has been asked for and not yet given; the Financial Services Commission's site (bvifsc.vg) and the Telecommunications Regulatory Commission's site answer with a challenge page or 403; the House of Assembly's site no longer serves its pages. Only the FAOLEX copies and the Acts and instruments the International Tax Authority and the Eastern Caribbean Supreme Court publish themselves are taken.
- **Orders in Council with no recorded day.** Orders that come into force on a day appointed by proclamation, by a Gazette notice or by a treaty taking effect, or immediately after other legislation comes into force, and Orders served only as page scans, are held: their list is in `data/held.json`.
- **Case law.** The judgments of the Eastern Caribbean Supreme Court for the Virgin Islands are in a separate repository.
- **Headings and notes.** Part, chapter and cross-headings, footnotes and the explanatory note are left out, and curly quotes are written as straight quotes.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| [legislation.gov.uk](https://www.legislation.gov.uk/uksi/2007/1678/made) (The National Archives) | UK statutory instruments, as made | no | The Virgin Islands Constitution Order 2007 (SI 2007/1678), read from the publisher's XML |
| [legislation.gov.uk](https://www.legislation.gov.uk/all?title=virgin%20islands) (The National Archives) | Orders in Council made for the Virgin Islands, as made | no | XML, or for Orders before 1987 the text layer legislation.gov.uk serves over its scans; Orders with scans only are held |
| [legislation.gov.uk](https://www.legislation.gov.uk/all?title=overseas%20territories) (The National Archives) | Orders in Council that extend to the Virgin Islands among the Overseas Territories, the Caribbean Territories, the West Indies or the Leeward Islands, as made | no | Taken when the Order names the Virgin Islands among the territories it extends to, or amends an Order that does |
| [FAOLEX](https://faolex.fao.org/) (FAO Legal Office) | Acts, Ordinances and subsidiary legislation, as enacted or made | no | Secondary copies (`Source-status:` trailer); mostly FAO's text layer over page scans |
| [Hugging Face: endomorphosis/ipfs_british_virgin_islands_laws](https://huggingface.co/datasets/endomorphosis/ipfs_british_virgin_islands_laws) (third-party dataset, snapshot 2026-09-10) | Revised-edition Acts of the Attorney General's Chambers (laws.gov.vg), consolidated | no | Secondary copy of the PDFs' text layer (`Source-status:` trailer); each Act dated on the day its Revised Edition says it shows the law as at; the dataset's own dates are not used |
| [International Tax Authority](https://bviita.vg) | Acts and statutory instruments on tax co-operation, beneficial ownership and economic substance, as enacted or made | no | The Authority's PDFs as gazetted; revised editions and unofficial consolidations are left out |
| [Eastern Caribbean Supreme Court](https://www.eccourts.org) | Court rules and fees made for the Virgin Islands; practice directions that apply in the Territory | no | The Court's PDFs; directions for other Member States are left out |
| [Wikidata](https://www.wikidata.org/wiki/Q25305) | Facts about the legal system | the item's history; one snapshot here | Courts, legal texts and the state; not law |

## Licence

See [`LICENSE`](LICENSE). The Orders in Council are Crown copyright, reused from legislation.gov.uk under the Open Government Licence v3.0; the FAOLEX copies are reused under FAO's terms, with credit; the Acts and instruments from the International Tax Authority and the Eastern Caribbean Supreme Court are the law and court rules of the Virgin Islands, as those bodies publish them; the Wikidata facts are CC0 1.0, and Lexifina's own contributions (the history, commit messages, tables and tools) are CC0 1.0.

No AI model wrote, translated or changed legal text; the scripts were written by an AI model (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
