# ADR-007: US English for all written content

**Status:** Accepted · December 22, 2026
**Owner:** Prabhu Sadasivam
**Applies to:** everything Prabhu's Deep Space Labs writes or publishes, in this repository and the companion
research repositories (`voyager1-analysis`, `andromeda-research`, `3I-Atlas-Research`,
`universe-inside-blackhole` and the archive repository, now private under ADR-009).
**Builds on:** ADR-006 (editorial visual system), which sets the tone; this ADR sets the language.

## Context

The site has no written language standard. An audit on December 22, 2026 found mostly US English with
UK spellings mixed in:

| Repository | UK forms | US forms | Most frequent UK forms |
|---|---|---|---|
| deep_space_portal | 153 in 34 files | 1,378 | labelled, centre, colour, grey, modelling |
| andromeda-research | 79 in 17 files | 64 | centre, colour, labelled |
| voyager1_project | 4 | 117 | centre, visualisation |
| universe-inside-blackhole | 5 | 9 | analyse, summarise, programme |
| 3I-Atlas-Research, archive repository | 0 | 27, 18 | none |

Much of the UK spelling arrived with recent editorial copy, including the homepage tagline ("our cosmic
neighbourhood") and the word "programme". Dates were written day-first ("18 November 2026") in prose,
while the NASA sources most cited on the site write them month-first ("Nov. 18, 2026").

Mixed spelling on one page reads as careless to both of the site's audiences: scientists, who notice
inconsistency as a proxy for rigor, and executives, who notice it as a proxy for polish. The site's
primary sources (NASA, JPL, NOAA) publish in US English, and so do most of the site's readers.

## Decision

All text we write is in **US English**, with Merriam-Webster as the spelling reference.

### 1. Scope

The standard applies to everything we write:

- web pages and templates: headings, body text, captions, alt text, chart titles, axis labels and legends;
- page metadata: `<title>`, descriptions, Open Graph and JSON-LD;
- API messages and error text;
- documentation: ADRs, tickets, READMEs and essays (including `docs/the-voyager-story.md`);
- code comments, docstrings, log messages, commit messages, pull request descriptions and issues;
- research write-ups and papers in the companion repositories.

### 2. Spelling

| Pattern | Use (US) | Not (UK) |
|---|---|---|
| -or | color, behavior, favor, honor, neighbor, neighborhood | colour, behaviour, favour, honour, neighbour |
| -er | center, meter, kilometer, liter | centre, metre, kilometre, litre |
| -ize / -yze | organize, recognize, summarize, serialize, visualize, analyze | organise, recognise, summarise, serialise, visualise, analyse |
| Single l before a suffix | labeled, modeling, traveled, canceled, signaling | labelled, modelling, travelled, cancelled, signalling |
| -og | catalog | catalogue |
| -se nouns | license, defense, offense | licence, defence, offence |
| Other words | program, gray, aluminum, judgment, aging, maneuver, artifact, inquiry | programme, grey, aluminium, judgement, ageing, manoeuvre, artefact, enquiry |
| Function words | toward, while, among, learned, spelled | towards, whilst, amongst, learnt, spelt |

"Analyses" stays: it is also the US plural of "analysis".

### 3. Dates and times

- **Prose:** month first, full month name, comma before the year: *December 22, 2026*; without a year,
  *November 18*.
- **Compact UI** (figure notes, timelines, rails): abbreviated month first: *Dec 22, 2026*, *Nov 18*.
- **Data, tables of record, file names, URLs and APIs:** ISO 8601: *2026-12-22*, `2026-12-22T10:16:07Z`.
- **Times:** 24-hour UTC, which is the scientific convention: *10:16 UTC*. Do not convert to a US time zone
  unless the source states one, and then give both (*10:16 UTC, 5:16 a.m. EST*).

### 4. Numbers, units and punctuation

- Decimal point and comma thousands separator: *25.8 billion km*, *10,000 simulations*. A billion is 10⁹.
- SI units with their symbols (km, AU, nT, cm⁻³). When a unit is spelled out, use the US spelling
  (*kilometer*, *meter*).
- Double quotation marks, with single marks for a quote inside a quote. In prose, periods and commas go
  inside the closing quotation mark; code, file names and literal strings are quoted exactly as they are.
- Use the serial (Oxford) comma in new and edited text: *measured, model, or simulated*. Existing lists
  are not rewritten just to add one.

### 5. Exceptions: keep the original

- **Quotations:** quoted words keep the speaker's or author's spelling.
- **Proper names and cited titles:** organizations, journals, missions, papers and datasets keep their
  own spelling (for example *Monthly Notices of the Royal Astronomical Society*, *European Space
  Operations Centre*).
- **Identifiers:** existing URLs, routes, API fields, file names, CSS classes, configuration keys and
  third-party parameters are not renamed only for spelling, because renaming them breaks links and
  clients. New identifiers use US spelling. CSS is already US (`color`, `center`).
- **Published and dated records:** versioned papers with a DOI or arXiv identifier, and git history, are
  not rewritten. Neither are dated research records whose wording is part of the evidence: forecasts
  committed before the data they predict (for example `pre-dr4-forecast.md` in `andromeda-research`),
  published update notes, reproduction logs, evidence ledgers, run outputs under `runs/`, and text that
  research runners write into result files. The next record adopts this standard.

### 6. Language tags

HTML pages declare `lang="en-US"`, and pages with Open Graph tags add `og:locale` `en_US`. Structured
data (JSON-LD) inherits the page language; add `inLanguage` only where a schema requires it.

### Implementation

| File | Role |
|---|---|
| `scripts/check_us_english.py` | Flags UK spellings and day-first dates, with file, line, the word found and the US form. Exits 1 when anything is found. In Python files it reads only comments, docstrings and string literals, so identifiers are never flagged; in notebooks it reads cell sources and never saved outputs. Proper names live in `ALLOWED_PHRASES`; a deliberate exception carries the marker `us-english: ignore` on its line. Each repository keeps its own copy, with its scan folders and exempt records set in `DEFAULT_PATHS` and `EXEMPT_PATHS`. This ADR and the script itself are exempt because they list UK forms on purpose. |
| `docs/us-english-adr.md` | This record. |

## How to verify

1. Run `python scripts/check_us_english.py` (or pass specific paths). It must report
   `0 ADR-007 issue(s)`.
2. Read new text for the rules a script cannot check: vocabulary, quotation punctuation, the serial
   comma, and any exception in section 5.
3. For UI changes, the ADR-005 viewport matrix and the ADR-006 checklist still apply. Date and spelling
   changes can alter line lengths.

## Rollout

1. **This ADR and the checker** (this change).
2. **Portal conversion:** spelling, prose dates and `lang="en-US"` across templates, documentation and
   comments, with tests that assert exact text updated in the same change. Previewed before release.
3. **Companion repositories:** one pull request each, starting with `andromeda-research`, which has the
   most UK spelling. Each copies the checker.

## Consequences

**Positive**

- One consistent voice across the site and repositories, matching the primary sources it cites.
- The standard is testable: a single command finds every miss, so reviews no longer depend on someone
  noticing.
- Dates read the same way as NASA's own announcements.

**Costs and risks**

- A one-time conversion of about 230 places in the portal and about 80 in `andromeda-research`.
- Tests that assert exact dates or wording (for example the Voyager milestone date) must change with the
  text.
- Mechanical replacement could break an identifier or a quotation. The conversion is reviewed line by
  line against section 5, not applied with a blind search and replace.
- The checker uses a word list, not a dictionary, so it can miss rare UK forms. Review still matters.
