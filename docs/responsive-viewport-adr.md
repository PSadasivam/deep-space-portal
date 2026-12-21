# ADR-005: Every UI change must work across the supported viewport matrix

**Status:** Accepted · 20 December 2026
**Owner:** Prabhu Sadasivam
**Enforced by:** `scripts/check_viewports.py` (run before every UI pull request)

## Context

The portal is read on phones, foldables, tablets, laptops and very large monitors.
During the December 2026 homepage redesign, a review across real device sizes found
problems that a single desktop check missed:

- the hero image credit and controls overlapped the headline on every phone, in phone
  landscape, on tablet landscape and on short (720–820 px tall) laptop screens;
- the site bar overflowed sideways by 11 px on 320 px phones;
- `/architecture` overflowed by up to 210 px on phones, and `/voyager-light-day` by 32 px.

Each defect was invisible at the 1440 × 900 size used during development. Responsive
behaviour therefore has to be a written, testable requirement rather than an
after-the-fact spot check.

## Decision

Every change that affects layout, navigation, typography, imagery or interaction must be
verified against the viewport matrix below before it is merged.

### Viewport matrix

| Class | Viewports (CSS px, width × height) |
|---|---|
| Phones | 320×568 (smallest supported), 360×800, 393×852, 430×932 |
| Foldables | 344×882 (folded cover screen), 412×914 (flip, open), 884×1104 (book-style, open) |
| Phone landscape | 568×320, 844×390 |
| Tablets | 768×1024, 820×1180, 1024×1366 (portrait); 1180×820, 1366×1024 (landscape) |
| Laptops | 1280×720, 1366×768 (short screens) |
| Desktops | 1440×900, 1920×1080, 2560×1440 |
| Ultrawide | 3440×1440 |
| Browser zoom | 720×450 (a 1440×900 screen at 200 % zoom) |

The matrix is defined once in `scripts/check_viewports.py`; update this table and the
script together.

### Requirements at every viewport

1. **No horizontal page scrolling.** Content must reflow at 320 CSS px (WCAG 2.2
   SC 1.4.10 Reflow). Wide content (data tables, code, diagrams) scrolls inside its own
   container, never the page.
2. **No overlapping content.** Text, controls, image credits and sticky bars must not
   cover one another, including on short screens and in landscape.
3. **Navigation stays usable.** The site bar collapses to a menu button before items
   collide; every menu works by tap and keyboard, never hover alone; the current page in
   section bars (e.g. the Andromeda stage bar) is visible on load and after resize.
4. **Readable type.** Body text stays at least 16 px; headings scale fluidly
   (`clamp()`), and long-form text keeps a comfortable measure (about 45–80 characters).
5. **Touch targets** are at least 24 × 24 CSS px (WCAG 2.2 SC 2.5.8); primary actions
   aim for 44 × 44.
6. **Images and credits.** Images scale without distortion or cropping key subject
   matter; every third-party image keeps a visible, linked credit at every size.
7. **Motion.** Auto-advancing or animated content can be paused and does not
   auto-play when the visitor prefers reduced motion (WCAG 2.2 SC 2.2.2).
8. **Sticky elements** leave in-page link targets visible (`scroll-margin-top`).
9. **Very large screens.** Content keeps a maximum line length and stays centred;
   backgrounds may span the full width.

## How to verify

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/check_viewports.py                    # all public pages
python scripts/check_viewports.py / /andromeda       # specific pages
```

The script starts the app on a free local port, stubs `/api/*` so results do not
depend on NASA or catalogue availability, and fails on page overflow (naming the widest
element), hero overlap, brand/navigation collision, a hidden current page in the
Andromeda bar, failed same-origin requests and script errors.

Automated checks do not replace looking. For visual changes, also review screenshots at
one phone, one tablet, one short laptop and one large monitor, and state in the pull
request which viewports were checked.

## Consequences

- UI pull requests take a few minutes longer to verify; regressions such as those listed
  above are caught before release.
- Playwright and Chromium are development-only dependencies (`requirements-dev.txt`);
  production installs only `requirements.txt`.
- New pages must be added to `PAGES` in `scripts/check_viewports.py`.
- When new device classes become common, extend the matrix in this ADR and the script
  together.

## Baseline

On adoption: 20 public pages × 21 viewports = 420 checks, 0 issues, after fixing the
homepage hero credit placement, the 320 px site bar, `/architecture` wide tables and
inline code, and the `/voyager-light-day` distance figure and scale table.
