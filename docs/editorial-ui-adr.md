# ADR-006: An editorial visual system for research pages

**Status:** Accepted · 21 December 2026
**Owner:** Prabhu Sadasivam
**Applies to:** every page that presents research, data or essays. First adopted on the Voyager 1 hub
(`/voyager`), its data pages (`/voyager/trajectory`, `/voyager/magnetic-field`, `/voyager/plasma`) and essays
(`/voyager-light-day`, `/voyager-story`).
**Builds on:** ADR-005 (viewport matrix), which still applies to every change.

## Context

The site is read by two audiences at once: the scientific community, who judge a page by its data,
methods and citations, and professional executives, who judge it by clarity and restraint.

The original analytical pages were styled as a "mission-control dashboard": gold headings, gradient
page titles, gold-bordered perspective cards, filled grey tiles with bright teal values, pink-to-teal
gradient buttons, per-section colour themes (teal, gold, red, amber, purple), and charts with a
different pastel label box for every milestone. Reviewed in December 2026, these pages read as busy and
promotional to both audiences, competed with the data for attention, and looked inconsistent with the
redesigned homepage.

At the same time, a provenance review found charts showing simulated or model data under NASA source
labels. The visual system therefore has to carry meaning, especially about what kind of data a reader
is looking at, rather than decoration.

## Decision

Research pages follow one editorial visual system: **one accent colour, white type, thin rules instead
of boxes, and colour reserved for meaning.**

### 1. Colour has a job

| Colour | Token | Meaning; use only for this |
|---|---|---|
| Teal | `#4ecdc4` / light `#80e5dc` | The single accent: links, section labels, rules beside quotes and notes, chart series |
| Gold | `#ffd700` | A reference point: "today", the Sun, the reader's current page, the comparison baseline (e.g. Voyager 1 in the field ladder), a chart's headline series |
| Amber | `#ffc56e` | Caution: the **Simulated** data badge, "About this data" notes, mission-status notices |
| Green / blue | `#6ee7a8` / `#80c8ff` | The **Measured** and **Model** data badges only |
| White / greys | `#fff`, `#e8edf6`, `#c5cfdf`, `#b8c2d4`, `#8b97ab` | Headings, body text, secondary text, labels |

Do not use gradient text, per-section colour themes, or more than one accent on a page. Scientific
colour maps (for example magma or viridis in a spectrogram) are allowed where colour encodes a measured
quantity, and must keep a colour bar.

### 2. Layout and type

- Content sits in the site's **1120 px column** (the same as the site bar, homepage and footer).
- Page titles are white and left-aligned, scaling with `clamp()`; a one-line subtitle follows.
- Section labels are small, uppercase, letter-spaced teal text above a white heading.
- Sections are separated by **thin rules and whitespace, not boxes or panels**.
- Long-form text keeps a 45–80 character measure (ADR-005).
- **Data pages** keep text left-aligned with the charts. Where a measured block leaves empty space beside it, that space carries meaning (the perspective byline) rather than staying blank.
- **Essay pages** (`.container.v-essay`: `/voyager-story`, `/voyager-light-day`) use the same frame and left edge as data pages so nothing shifts between pages: a 46rem reading column plus a sticky right rail (`.essay-rail`: chapter list or key dates, current section highlighted). Below 1100 px the rail is hidden and the column fills the width.

### 3. Components

| Component | Pattern | Where |
|---|---|---|
| Hero | Full-bleed image, dark side for the headline, credit line beneath that states exactly what the image is | `voyager.html` |
| Section bar | Pill bar with chevron arrows for the reading path and a divider before essays; the current page is highlighted in gold | `_voyager_nav.html`, `_andromeda_nav.html` |
| Stat rows | Large white figure, short grey explanation, thin top rule; 4 → 2 → 1 columns | hub facts, magnetometer "at a glance", trajectory status |
| Perspective | Pull quote: teal side rule, small "MY PERSPECTIVE" label, no card. At ≥1100 px a page-level perspective shows the author byline (avatar, name, lab) in the space to its right | all data pages |
| Poem | Flush-left stanzas in an indented column with a thin rule; no centring, colour or mixed styles | `/voyager-story` epilogue |
| Chart note | Muted text with a thin teal side rule and a teal lead-in | under every chart |
| Evidence / process steps | Three columns, each under a teal top rule with a small label (Expected / Observed / Resolved) | hub heliopause evidence, field-direction puzzle |
| Timeline | Vertical rail, chapters, dated milestones with distance and a bar scaled to today; gold marks "today", dashed marks the future | `/voyager/trajectory` |
| Comparison ladder | Log-scale bars with filter buttons and a callout; the reference row is gold and always visible | `/voyager/magnetic-field` |
| Cards | **Only for navigation** (they are links): "Explore the data", essays | hub |
| Buttons | Teal outline, filling on hover; never gradients | data controls |
| Data badge | Measured / Model / Simulated, from the API's `data_kind` | `_data_badge.html` |

### 4. Charts

- Dark background (`#0c0c0c`), softened grid, white axis text, a plain title.
- One accent series in teal; gold for the reference series or "today".
- Label points directly with small plain text; no coloured label boxes.
- When data is dense, fade the raw series and overlay a clearly labelled average.
- The chart title or legend states the data source and kind, matching the page badge.

### 5. Content rules that the visual system depends on

- Every chart is labelled **measured**, **model** or **simulated** (`PROVENANCE` in `app.py`).
- Scientific claims cite their source (author, year and a DOI or official link).
- Images credit their source; our own renderings say how they were made.

### Implementation

| Piece | Responsibility |
|---|---|
| `templates/_editorial_theme.html` | Theme and shared components for all Voyager pages: header, perspective, panels, chart notes, stat strip (`.v-stats`), section with intro (`.v-section`), three-step explainer (`.v-steps`) and long-form essay rules. Included after the page's stylesheet; selectors are prefixed with `body` so they override page and responsive rules of the same class. `andromeda_leadership.html` opts out through an empty `voyager_theme` block |
| `templates/dashboard.html` | Reference implementation of a data page (`/voyager/magnetic-field`): header, section bar, stat strip, perspective, chart, comparison ladder, three-step explainer, journey links |
| `templates/voyager.html` | Hub: hero (simulated magnetometer record from `scripts/make_voyager_hero.py`), stat rows, evidence, cards, essays |
| `templates/_voyager_nav.html` | Section bar with chevrons and essay divider |
| `templates/_data_badge.html` | Provenance badge rendered from `data_kind` |
| `app.py` (`create_*_plot`) | Chart styling per section 4 |

New pages should be written in this style directly rather than relying on overrides.

## How to verify

Before merging a UI change to a research page:

1. Run `python scripts/check_viewports.py <pages>` (ADR-005).
2. Run `python -m pytest` (provenance and page-structure tests).
3. Review against this checklist:
   - [ ] One accent colour; gold and amber used only for their meanings above
   - [ ] No gradient text, no gold-bordered or filled content cards, no gradient buttons
   - [ ] Content in the 1120 px column; sections separated by rules, not boxes
   - [ ] Cards used only for navigation
   - [ ] Every chart shows its data kind; charts follow section 4
   - [ ] New scientific claims cite a source

## Consequences

- Pages look consistent with the homepage and with each other; the data, not the chrome, draws the eye.
- Meaning is carried by colour, so readers learn that amber means "simulated" and gold means "today".
- Legacy styles remain in older templates and are overridden by `_editorial_theme.html`; they should be
  removed as each page is next rebuilt.
- **Adoption roadmap:** 3I/ATLAS, Space Intelligence, Orbital Density and Live Orbit use `_editorial_theme.html`
  (December 2026); Black Hole, Mars and the Andromeda papers move to this system as they are next revised.

## Baseline

On adoption: all six Voyager pages (`/voyager`, `/voyager/trajectory`, `/voyager/magnetic-field`,
`/voyager/plasma`, `/voyager-light-day`, `/voyager-story`) follow this system and pass the ADR-005 viewport
matrix with 0 issues.
