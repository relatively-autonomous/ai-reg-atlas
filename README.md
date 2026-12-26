# CTL AI Regulation Atlas

A cumulative, student-coded register of how jurisdictions govern artificial intelligence, published by the
Centre for Technology and Law (CTL), Symbiosis Law School, Nagpur, as part of the Value Added Course on
AI Ethics and Legal Responsibility.

Each jurisdiction is a *plate*. A plate records, one row per legal instrument, what the instrument is, whom it
binds, what it requires, who enforces it, and the single most consequential gap in it, followed by a
plate-level synthesis: the governance model, the institutional map, two convergences with the wider atlas,
two gaps, and the coders' assumptions and limitations. Every plate names the students who coded its first version; the atlas is maintained and updated by the
Centre for Technology and Law, Symbiosis Law School, Nagpur.

**Release:** v1.0 (2026 cohort). **Last updated:** November 2026.

## Download for Hyvmind (v1)

[`ai-regulation-atlas.zip`](https://github.com/relatively-autonomous/ai-reg-atlas/releases/download/v1/ai-regulation-atlas.zip) (123 KB, GitHub Release [v1](https://github.com/relatively-autonomous/ai-reg-atlas/releases/tag/v1)) — sha256 `c9b406cdecfa359b186f3403100ae95c54118ebb82f0a05c71e2582e454d65b6`

The ZIP packages the Atlas as a five-node Hyvmind graph (`curation → swarm → location → lawEntity → interpEntity`):

| Level | Count | Names | Payload |
|---|---|---|---|
| Curation | 1 | `AI Regulation Atlas (by CTL-SLSNG) (v1)` | attributes `publisher`, `release` |
| Swarm | 5 | `China (v1)`, `European Union (v1)`, `India (v1)`, `Japan (v1)`, `Nigeria (v1)` — one per coded plate | `_attributes.md` with `plateId`, `code`, `jurisdiction`, `as_of`, `members` |
| Location | 43 | one per instrument, named `<instrument name> (v1)` | `_attributes.md` with all coded instrument fields (`instrument`, `original_title`, `year`, `status`, `type`, `actor`, `systems`, `ai_defined`, `trigger`, `duties`, `duty_note`, `risk`, `tiers`, `rights`, `enf`, `remedy`, `gap`, `citation`, `src`); `_sources.md` with the source link |
| Law token | 0 | — | v1 adds no law tokens; instruments are locations |
| Interpretation token | 25 | five per swarm, directly in the swarm folder: `Governance Model (v1).md`, `Institutional Map (v1).md`, `Convergences (v1).md`, `Gaps (v1).md`, `Assumptions and Limitations (v1).md` | plate synthesis, split by field; frontmatter + readable markdown body |

Every node name ends with ` (v1)`. Characters not allowed in node names are sanitized (`/` → `-`, `:` → ` -`). The 29 "coming soon" jurisdictions on the coverage list are not graph nodes.

### Importing into Hyvmind

1. Download [`ai-regulation-atlas.zip`](https://github.com/relatively-autonomous/ai-reg-atlas/releases/download/v1/ai-regulation-atlas.zip) from the [v1 release](https://github.com/relatively-autonomous/ai-reg-atlas/releases/tag/v1), or use **check available** in the editor and pick `relatively-autonomous/ai-reg-atlas`.
2. In Hyvmind: **Notes → import zip** and pick the ZIP.

Use the editor ZIP import (or **check available**), not Graphs/Sources → import graph (`parseSourceGraphZip`): that importer only reads interpretation files inside law-token folders, and this graph has no law tokens. The editor importer reads `.md` files at any depth, so the five plate-synthesis files sit directly in each swarm folder.

### Extending the curation

Anyone can extend v1 by editing the ZIP directly: unzip it, add or edit nodes and synthesis files, and re-zip with the top-level `AI Regulation Atlas (by CTL-SLSNG) (v1)/` folder.

**Version rule:** every node name ends with its version, e.g. `India (v1)`. When you modify a swarm, bump the `(vN)` suffix of that swarm and the nodes you change (`(v1)` → `(v2)`); untouched swarms keep `(v1)`.

### Build

```sh
python3 tools/graph.py            # rebuild data/graph.json, build/graph/ and ai-regulation-atlas.zip
python3 tools/graph.py --check    # validate only
python3 tools/graph.py --serve    # http://localhost:8765/graph.json + /ai-regulation-atlas.zip
```

## Plates in this release

| Code | Jurisdiction | Governance model | Instruments | Binding | Soft law | Proposed | Contributors |
|---|---|---|---|---|---|---|---|
| EU | European Union | Comprehensive statute | 10 | 6 | 3 | 1 | 10 |
| IN | India | Hybrid | 12 | 5 | 4 | 3 | 16 |
| CN | China | Hybrid | 7 | 7 | 0 | 0 | 4 |
| JP | Japan | Soft-law-led | 9 | 3 | 6 | 0 | 3 |
| NG | Nigeria | Hybrid | 5 | 3 | 1 | 1 | 1 |

43 instruments in all. The remaining jurisdictions on the coverage list appear on the map marked
"coming soon".

## Repository layout

```
index.html                 the atlas (single page; map, plates, synthesis, citation)
data/jurisdictions.json    the coverage list shown on the map
data/plates/<code>.json    one file per coded plate: Part A instruments and Part B synthesis
data/atlas-register.csv    every instrument in one table, for cross-plate comparison (generated)
tools/build.py             validates the plates and regenerates the data embedded in index.html
tools/graph.py             builds the Hyvmind graph: data/graph.json, build/graph/ and ai-regulation-atlas.zip
ai-regulation-atlas.zip    the v1 Hyvmind ZIP (attached to GitHub Release v1)
data/graph.json            the graph in Hyvmind's public read shape (generated)
```
## Citing a plate

> &lt;Contributors&gt;, '&lt;Jurisdiction&gt;' in *CTL AI Regulation Atlas*, v 1.0 (Centre for Technology and Law,
> Symbiosis Law School Nagpur 2026).

Note: Each plate page shows the full citation with its contributors. Contributors are listed alphabetically on each plate. Codings follow the CTL codebook as designed by Dr. Anshuman Sahoo, the VAC facilitator and faculty-in-charge of the Centre for Technology and Law. 
