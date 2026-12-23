# Deep Space Portal

Public web portal for the Deep Space Research platform. Serves Voyager 1 analysis, 3I/ATLAS research, black hole cosmology, and live near-Earth space data (asteroids, space weather, satellites) at [prabhusadasivam.com](https://prabhusadasivam.com).

## Architecture

```
deep_space_portal/
├── app.py                          Flask application (12 routes, 7 API endpoints)
├── templates/                      Jinja2 HTML templates
├── Images/                         Static assets
├── deep_space_portal.nginx.conf    Nginx reverse proxy config
├── deploy_portal.sh                EC2 deployment script
├── requirements.txt                Python dependencies
└── docs/                           Documentation
```

The portal imports science modules from the sibling [voyager1-analysis](https://github.com/PSadasivam/voyager1-analysis) project via `sys.path`. Science code has no awareness of the portal.

## Quick Start

```bash
# Clone both repos into the same parent directory
git clone https://github.com/PSadasivam/deep-space-portal.git
git clone https://github.com/PSadasivam/voyager1-analysis.git

cd deep-space-portal
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000.

## Andromeda publication

`/andromeda/dr4-update` presents all three completed M31-only experiments beside
the original reference and invites independent verification. It does not claim
independent validation or extrapolate the frozen forecast map. The original
`/andromeda/forecast` article is preserved with a dated link to the update.

The page and scientific figures share the generated
`Images/andromeda_dr4_results.json` snapshot of research commit `7c45b1d`.
Regenerate the six PNGs, JSON, and downloadable plotting source from the sibling
research checkout with:

```powershell
.\.venv\Scripts\python.exe scripts\plot_dr4_update.py --out-dir ..\deep_space_portal\Images
```

Run that command **in the research repository**, not the portal. No simulation
or research-repository import runs on a website request. Check the page and all three
chart enlargements on desktop/mobile before publication. Solar-track and
three-clock work remain separate.
The first-pericenter schematic uses common-scale center separations, not galaxy
sizes or simulated trajectories. Its comparison table reports physical Gyr,
finite-outcome denominators, and censoring from the same committed summaries.

### Leadership reflections

`/andromeda/leadership` is a first-person essay, explicitly labeled personal
commentary rather than scientific evidence. A distinct executive summary follows
the DR4 page's reproducibility materials. The homepage's `#leadership-insights`
section links directly to the Andromeda essay and Voyager story, following the
About, Our Philosophy and Scientist-Leader sections. The hero keeps only the
three research menus; beneath them, a short first-person reflection explains
that leadership reflections appear where the science inspires them and links
to the Andromeda essay.
Our Philosophy briefly introduces disciplined analysis, lifelong curiosity and
long-horizon thinking. The Scientist-Leader theme and its signature
motto connect the homepage's research and personal leadership perspectives.
These five content sections share a 1040px outer container, aligned headings and
responsive gutters. On desktop the hero uses the same column: the profile photo
sits beside the title block, and the research menus and reflection form a second
row starting at the section headings' left edge;
back-to-top markers sit beside their heading text. Narrative text stays left-aligned within a narrower reading
width, while the short Leadership Insights introduction spans its card grid.
Philosophy remains a compact three-column band above the leadership essay
cards, with both grids stacking on mobile.
The essay opens with the author's engineering-transformation experience and
links to the official Spring Framework and AWS AI-DLC workflow sources.
No standalone `/leadership` collection route is introduced.
The essay extends the Voyager long-form
template through named blocks, preserving that page's existing content. It uses
the shared site bar (`_site_bar.html`), with Leadership highlighted, followed by the shared Andromeda section bar (`_andromeda_nav.html`)
used on all four Andromeda pages: Stages 1–5 plus Leadership Insights, with the
current page marked and stages without pages shown by status rather than linked.
The header is deliberately minimal: title, subtitle, date
and reading time, and a link back to the research. The essay's own closing note
and the footer disclaimer carry the personal-commentary disclosure. The table of
contents and article text remain usable without JavaScript; quote-copy
controls and reading progress progressively enhance the page. Clipboard failures
offer selectable text instead of reporting success.
The essay's outer panels share the header's width and dark surface, while the
text retains a constrained reading width. The credited pericenter schematic is
not shown in the essay; it remains on `/andromeda/dr4-update` with its caveats
and serves only as the essay's social-sharing preview image.

Reading time uses only the server-rendered essay (including tables and its
leadership flow), rounded up at 200 words/minute; navigation is excluded. Publication/modification dates are editorial
values in the article template and sitemap, not the request date. Confirm these
against the actual release date before publishing a later-reviewed batch.

Source comparison checked on December 20, 2026:
- Wu, Huang and Zhang, [arXiv:2612.10982v2](https://arxiv.org/html/2612.10982v2):
  1,713 M31 and 1,292 M33 disk supergiants; proper motions
  `(36.57 +/- 2.15, -24.93 +/- 2.29)` and
  `(58.41 +/- 2.51, 10.34 +/- 2.39)` microarcseconds/year, respectively;
  94.3% merger probability within 10 Gyr. This is a separate joint-input study.
- Gaia Collaboration / Jimenez-Arranz et al.,
  [arXiv:2612.04025v1](https://arxiv.org/html/2612.04025v1), Table 4 and
  Section 4.3: adopted full-sample M31 motion `(19, -68)` microarcseconds/year,
  with asymmetric statistical and systematic uncertainties. The historical
  experiment retains this version, original M33 inputs and 9.77792221 Gyr horizon.
- Source discrepancy: the Gaia HTML's Section 4.3 cross-references "Table 8",
  while the measurement table's displayed caption is "Table 4". The measured
  values and full-sample interpretation agree with the preserved research report;
  the page cites the displayed Table 4 and Section 4.3. Neither source establishes
  how much each input or modeling difference contributes to the differing outcomes.

Discoverability uses the existing sitemap and `/ai-index`, with commentary
separated from research. No chatbot, internal search index or `llms.txt` source
exists in this portal; none is introduced. The `/api/` robots restriction remains.

Validate with:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_andromeda.py tests\test_facts.py tests\test_voyager_light_day.py -q
```

Also check direct section links, keyboard navigation, copy success/fallback,
no-JavaScript reading and reduced motion. No separate frontend build or lint
command is configured.

### Viewport conformance (ADR-005)

Every UI change must pass the viewport matrix in
[docs/responsive-viewport-adr.md](docs/responsive-viewport-adr.md): phones from
320 px, foldables (open and closed), phone landscape, tablets in both
orientations, short laptops, large and ultrawide monitors, and 200 % zoom.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts\check_viewports.py
```

### Editorial visual system (ADR-006)

Research pages follow the editorial visual system in
[docs/editorial-ui-adr.md](docs/editorial-ui-adr.md): one teal accent, white
type, thin rules instead of boxes, gold only for reference points (today, the
Sun, the current page) and amber only for simulated data. Every chart states
whether it shows measured, model or simulated data. The Voyager 1 hub
(`templates/voyager.html`) is the reference implementation; the Voyager data
pages apply it through `templates/_editorial_theme.html`. Review UI changes
against the checklist in the ADR as well as the ADR-005 viewport matrix.

### US English (ADR-007)

All written content (pages, metadata, docs, comments, commit messages and research write-ups) is in US
English, with month-first dates in prose (*December 22, 2026*) and ISO 8601 in data and APIs. See
[docs/us-english-adr.md](docs/us-english-adr.md) for the rules and exceptions (quotations, proper
names, existing identifiers). Check before opening a PR:

```powershell
.\.venv\Scripts\python.exe scripts\check_us_english.py
```

### Romakon, the curated archive (ADR-008, ADR-009)

The site's historical context comes from **Romakon**, our curated archive of a century of space
records. It is a proprietary asset: the site shares what it shows (rankings, aggregates, coverage and
freshness), never the records. There are no downloads, no row-level or bulk endpoints, and no
endpoints that rank caller-supplied values. The archive's code and schema are private; the portal
reaches it only through the `romakon.py` interface in the directory named by `ROMAKON_HOME`, and every
page works without it. Upstream sources are always credited and linked. See
[docs/data-asset-adr.md](docs/data-asset-adr.md) and [docs/romakon-adr.md](docs/romakon-adr.md),
including their pull-request checklists. Findings are published at `/romakon`, in the Field Notes and
in the public [romakon-insights](https://github.com/PSadasivam/romakon-insights) repository.

### Zenodo releases (ADR-010)

`romakon-insights` and `andromeda-research` are connected to Zenodo: each GitHub release becomes a
permanent, public record with a DOI (Romakon Insights: [10.5281/zenodo.25577019](https://doi.org/10.5281/zenodo.25577019)).
Releases are deliberate research milestones and follow the checklist in
[docs/zenodo-adr.md](docs/zenodo-adr.md). This repository and the private archive are never connected.

## Related Repositories

| Repository | Purpose |
|------------|---------|
| [deep-space-portal](https://github.com/PSadasivam/deep-space-portal) | Web portal (this repo) |
| [voyager1-analysis](https://github.com/PSadasivam/voyager1-analysis) | Voyager 1 science modules |
| [romakon-insights](https://github.com/PSadasivam/romakon-insights) | Field Notes, published aggregates and the predictions record from the Romakon archive |

## Documentation

- [Getting Started](docs/getting-started.md)
- [AWS Deployment](docs/aws-deployment.md)
- [Portal Separation Ticket](docs/portal-separation-ticket.md)

## License

See individual project repositories for license information.
