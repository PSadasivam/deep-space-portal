# ADR-009: ROMAKON, a named private archive with a public insight layer

**Status:** Accepted · December 23, 2026 · Amended December 23, 2026 (wordmark, brand family, story page)
**Owner:** Prabhu Sadasivam
**Supersedes:** ADR-008 section 5 ("The method stays open"). ADR-008's other sections still apply.
**Applies to:** the curated archive, every repository that touches it, every page and API on
prabhusadasivam.com that draws on it, and the public insights repository.
**Builds on:** ADR-006 (provenance), ADR-007 (US English) and ADR-008 (shared as insight, never as raw data).

## Context

ADR-008 made the curated archive a proprietary asset but kept its code public, on the grounds that
open methods earn scientific trust. Two things have changed since:

1. **The archive has become the product.** Field Notes from the Archive (December 22, 2026) showed
   what the archive is for: findings that neither its sources nor a casual reader of them would
   produce. An asset that is shown to scientists and executives needs a name, a home page and a
   durable, citable record of what it has found.
2. **Method is part of the moat.** The decisions that make the archive trustworthy (how Kp values that
   GFZ and NOAA round differently are reconciled, which refined predictions are pruned, which vintages
   are kept and how) are learned, not obvious. Publishing the code hands over those lessons along
   with the schema. Readers do not need the code to check our findings: every figure can be
   reproduced from the public sources each note names.

Exposure so far: the archive's code repository was public from April 19 to December 23, 2026,
with no forks or stars. Older versions of the public portal mention its internal names. Both are
accepted; history is not rewritten.

## Decision

### 1. The archive is named ROMAKON

**ROMAKON** (pronounced *ROH-mah-kon*, always written in capitals as a wordmark) is the name of the
curated archive. Its descriptor is "A Living Archive of Our Cosmic Neighborhood". Lowercase `romakon`
appears only in identifiers and URLs (`/romakon`, `romakon.py`, `romakon-insights`).

The name comes from the *Romaka Siddhānta*, "the doctrine of the Romans", one of the five schools of
astronomy that Varāhamihira summarized in the sixth-century *Pañcasiddhāntikā* at Ujjain. The
Romaka drew on Greek astronomy (the epicycle theory, Hipparchus's tropical year and the Metonic cycle,
per MacTutor) that reached India from the Greco-Roman world and was reworked into a tradition of its
own. ROMAKON is a modern coinage inspired by that tradition; the *-on* ending echoes photon and
electron and nods to the tradition's Greek roots. The founder's story, including the ROMAKA license
plate he has carried for more than a decade, is at `/romakon/story`. Its original text is lost; it survives only because Varāhamihira collected, condensed and
preserved it. That is the archive's purpose: draw on the work of many agencies, curate it into
something new, and keep what would otherwise be lost.

Brand family:

| Name | Purpose |
|---|---|
| Prabhu's Deep Space Labs | The independent research practice and parent identity |
| ROMAKON | The curated astronomical research archive |
| ROMAKON Insights | Scientific findings and analytical research (`romakon-insights`) |
| Field Notes | Accessible, story-driven research publications |
| ROMAKON Predictions | Dated, measurable, falsifiable predictions |
| ROMAKON Intelligence | Reserved: AI-assisted research and discovery. Not shown publicly until it has demonstrable research capabilities |

The family above is an internal naming guide. Public pages present it to visitors as four paths only:
The Archive, Insights, Predictions and Our Story (`/romakon#explore`).

Usage rules:
- Mark the name **ROMAKON™** at its first prominent use on a page and in the site header until it is
  registered; never ® before registration.
- List a collection as live only when its records are in the archive and refreshed on a schedule;
  label others "In development" or "Planned".
- Every public count says what it counts and when: **recorded** (dated up to the moment of counting),
  **predicted** (future dates, excluded from history) or **held** (both). Field Notes are dated snapshots;
  correct them with a dated note, never silently (see `/romakon#counting`).
- Do not use internal repository, file, table or column names in any public material.
- Trademark clearance and filing (likely classes 9, 41 and 42) are handled outside the
  repositories. On December 23, 2026, romakon.com, .org, .net, .io and .ai appeared unregistered.

### 2. Private

The archive's repository is private: code, schema, ingest, normalization, rankings, infrastructure as
code, the internal catalog and the scripts that produce published charts. So are its file names, table
names and server paths.

### 3. Public

| Surface | What it holds |
|---|---|
| `/romakon` on prabhusadasivam.com | The name and its story; live aggregates (records, date ranges, update cadence, last refresh); every source with its license; the Field Notes; the predictions on record |
| Public insights repository (`romakon-insights`) | Each Field Note in Markdown; the aggregates behind each published chart; the predictions record, timestamped by git; citation metadata. Text under CC BY 4.0 |
| The portal's code | The `romakon.py` interface only, loaded from the `ROMAKON_HOME` directory. It offers four calls, all aggregates: `summary`, `percentile`, `freshness` and `holdings`. Portal tests use a fake with the same contract, so they never build the schema |

ADR-008's limits still bind every public surface: no downloads, no row-level or bulk endpoints, no
rankings of caller-supplied values.

### 4. Trust without open code

Credibility now rests on what readers can check:
- **Methods described in prose** in each note: which records, which filters, which statistics.
- **Every finding is reproducible** from the named public sources, which stay linked.
- **Predictions are registered before the data exists** and scored in public, whatever the outcome.
- **Collaboration on the archive itself** is a deliberate, separate agreement (ADR-008).

## How to verify

For every pull request to the public portal or the insights repository:

- [ ] No internal table, column, file or path name of the archive appears in code, tests, docs or pages.
- [ ] The portal reaches the archive only through `_romakon()` and its four calls.
- [ ] New insight figures name their upstream sources and are reproducible from them.
- [ ] Insights repository data files hold presentation-scale aggregates only, never records.

Periodically: confirm that the archive repository is private and that the server pulls it with a
read-only deploy key.

## Consequences

**Positive**
- **Recognizable asset:** the archive has a name the site, the notes and future work can build on.
- **Wider moat:** method lessons stay with us along with the data and its vintages.
- **Citable public record:** the insights repository gives researchers something to cite and gives
  predictions a timestamp nobody can dispute.

**Costs and risks**
- **Less scrutiny of code:** some scientists value open code; we answer with reproducible findings
  and openly stated methods.
- **More operations:** the server needs a deploy key, and portal changes that touch the archive need a
  matching change to `romakon.py` in the private repository.
- **Earlier exposure:** earlier public versions of the code and docs remain in history.
