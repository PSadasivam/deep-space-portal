# ADR-010: Zenodo archives deliberate research releases with permanent DOIs

**Status:** Accepted · December 23, 2026
**Owner:** Prabhu Sadasivam
**Applies to:** every PSadasivam repository connected to Zenodo, every release made from one, and every
page or document that cites the resulting DOIs.
**Builds on:** ADR-008 (shared as insight, never as raw data) and ADR-009 (ROMAKON: private archive, public
insights).

## Context

The site now makes claims that should outlive any one platform: Field Notes with published aggregates, and
predictions registered before the data exists (P-2026-01 is scored after March 31, 2028). A git commit
timestamp is good evidence, but it lives on GitHub, which we control and could rewrite. Researchers also
expect to cite a DOI, not a repository URL.

Zenodo, run by CERN, archives GitHub releases and mints a DOI for each, free of charge. Its GitHub
integration has two properties that shape this decision:

1. **Every release of an enabled repository is archived automatically:** a public snapshot of the whole
   repository at that tag.
2. **Archived files are permanent.** A published record's files cannot be deleted or replaced; only its
   descriptive details (title, type, description and so on) can be edited, and the DOI stays the same.

So enabling a repository is a publishing decision, and every release from it is an irreversible one.

## Decision

### 1. Which repositories are connected

| Repository | Zenodo | Record type | Reason |
|---|---|---|---|
| `romakon-insights` | **Enabled** | Dataset | Built for permanent publication: findings, aggregates, the predictions record (ADR-009) |
| `andromeda-research` | **Enabled** | Software | Publishes the forecast committed before Gaia DR4, with its data and code, for verification |
| `voyager1-analysis`, `3I-ATLAS-research`, `universe-inside-blackhole` | Off | — | Enable only for a deliberate, citable release, recorded by amending this table |
| `deep-space-portal` | **Never** | — | Website code; routine releases would clutter the scholarly record |
| `deep-space-db` (ROMAKON archive) | **Never** | — | Private (ADR-009); Zenodo would publish its code and schema permanently |

Zenodo login is through the GitHub account `PSadasivam`; the creator on every record is Prabhu Sadasivam,
ORCID 0009-0008-0069-693X.

### 2. What deserves a release

A release marks a research milestone, not routine work:
- a new Field Note and its aggregates;
- a newly registered prediction, or the scoring of one;
- a frozen forecast or a published update to one;
- a correction to published figures (a new version that states what changed and why).

Version numbers follow `vMAJOR.MINOR.PATCH`: MINOR for new notes or predictions, PATCH for corrections,
MAJOR for a change in structure or scope. Edits between releases stay on GitHub and are not archived.

### 3. Release checklist

Before `gh release create` (or a release in the GitHub web interface):

- [ ] Everything in the repository may be public forever: no secrets, no records from the archive, only
      presentation-scale aggregates (ADR-008), no internal names (ADR-009).
- [ ] Every upstream source is credited with its license and required citation.
- [ ] US English (ADR-007).
- [ ] `.zenodo.json` exists and is valid JSON. Zenodo uses it in preference to `CITATION.cff`.
- [ ] `CITATION.cff` validates (`cffconvert --validate`) and agrees with `.zenodo.json`.
- [ ] The release notes summarize what is new, in plain language, with dates.

### 4. Metadata

- `.zenodo.json` sets the record type (`upload_type`), title, description, creator with ORCID, license,
  keywords and related links (the site pages the record documents or supplements). Without it Zenodo
  defaults to Software; this happened to `romakon-insights` v1.0.0 and is corrected by editing the
  record's type, which keeps the DOI.
- `CITATION.cff` carries the same facts for GitHub's "Cite this repository" button and records both DOIs.

### 5. Which DOI to cite

Each enabled repository has a **concept DOI** (all versions; resolves to the latest) and a **version DOI**
per release (exact content).

- Cite the **concept DOI** for the work in general: README badge, "How to cite", `/romakon`.
- Cite the **version DOI** wherever exact wording matters, above all for a registered prediction: it proves
  what was predicted and when, independently of GitHub.

### 6. Permanence and corrections

- Never try to remove a release by deleting the tag; the Zenodo record remains. Correct by releasing a new
  version that explains the change.
- Registered predictions are never edited after release. The result is added in a later release, alongside
  the unchanged original.
- If a repository was enabled by mistake, turn it off in Zenodo before making any release.

## Records

| Repository | Concept DOI | Releases |
|---|---|---|
| `romakon-insights` | [10.5281/zenodo.25577019](https://doi.org/10.5281/zenodo.25577019) | v1.0.0, December 23, 2026: Field Note 01 and prediction P-2026-01, [10.5281/zenodo.25577020](https://doi.org/10.5281/zenodo.25577020); v1.0.1, December 23, 2026: correction to Field Note 01's archive total (recorded vs predicted), [10.5281/zenodo.25582968](https://doi.org/10.5281/zenodo.25582968); v1.1.0, December 23, 2026: Field Note 02, The Past Is Still Changing, [10.5281/zenodo.25584672](https://doi.org/10.5281/zenodo.25584672) |
| `andromeda-research` | [10.5281/zenodo.25578706](https://doi.org/10.5281/zenodo.25578706) | v1.0.0, December 23, 2026: reproduction, pre-DR4 forecast (tag `pre-dr4-forecast-v1`), Stage 3 screening and the first Gaia DR4 update, [10.5281/zenodo.25578707](https://doi.org/10.5281/zenodo.25578707); v1.1.0, December 30, 2026: Stage 3 stress tests and Stage 4 three clocks, [10.5281/zenodo.25783859](https://doi.org/10.5281/zenodo.25783859); v1.1.1: Stage 5 review and Sawala retraction, [10.5281/zenodo.25784579](https://doi.org/10.5281/zenodo.25784579); v1.2.0: later-measurement update, [10.5281/zenodo.25797026](https://doi.org/10.5281/zenodo.25797026) |

Add a row or release here in the same change that cites a new DOI.

## How to verify

- In Zenodo's GitHub settings, only the repositories marked Enabled in section 1 are switched on.
- Each DOI in the Records table resolves (`curl -sI https://doi.org/<doi>` returns a redirect to Zenodo).
- `romakon-insights` contains `.zenodo.json` and a valid `CITATION.cff` with both DOIs.

## Consequences

**Positive**
- **Citable:** researchers can cite ROMAKON's findings with a DOI, and those citations count toward the
  author's ORCID record.
- **Independent timestamps:** predictions are frozen outside our own infrastructure, which strengthens
  the credibility ADR-009 relies on.
- **Durable:** the published work survives changes to GitHub, the site or this repository.

**Costs and risks**
- **Irreversible:** a mistaken release cannot be withdrawn, only superseded; the checklist exists for that.
- **Two metadata files** must be kept in step.
- **Third-party dependency:** Zenodo's policies and availability are outside our control, though records
  and DOIs are designed to persist.
