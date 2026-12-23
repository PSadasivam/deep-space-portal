# ADR-008: The curated data asset is shared as insight, never as raw data

**Status:** Accepted · December 22, 2026
**Owner:** Prabhu Sadasivam
**Applies to:** the deep_space_db corpus (historical baselines and the planned vintage archive), every
page and API on prabhusadasivam.com that draws on it, its backups, and any future export or
integration.
**Builds on:** ADR-006 (every figure states its provenance) and ADR-007 (US English).

## Context

deep_space_db holds curated historical baselines that the site now uses for context:

| Baseline | Records (December 22, 2026) | Coverage | Upstream sources and terms |
|---|---|---|---|
| Planetary Kp index | 277,520 three-hour readings | 1932 to today | GFZ Potsdam (CC BY 4.0, doi:10.5880/Kp.0001) and NOAA SWPC (public domain) |
| Asteroid close approaches within 0.05 AU of Earth | about 34,000 | 1900 to today, plus about 30 days of predictions | NASA/JPL close-approach data (public domain) |

The value is not the underlying observations, which belong to and remain freely available from
their sources. It is what we add:
- **Unification:** one schema, one timeline and one quality bar across the sources.
- **Correction:** for example, snapping Kp thirds that GFZ and NOAA round differently, and removing
  close-approach predictions that JPL has since refined.
- **Currency:** scheduled updates, monitored for freshness.
- **Insight:** rankings and context written for both of the site's audiences.

Two facts shape the decision:

1. **Today the corpus is reproducible from public sources.** The ingest code is public
   (deep-space-db), and the production database was rebuilt from scratch in about five minutes on
   December 22, 2026. Because ingests overwrite values as sources revise them, the corpus holds only
   what the sources serve today. Keeping the code private would slow a copy but not prevent one.
2. **The raw corpus is not exposed today.** No database file has ever been committed (deep-space-db
   ignores `*.db`). Nginx only proxies to the app, plus its default error pages. The server's home
   folder is private, and HTTP probes for the file return 404 or 400. Backups sit in a versioned
   bucket with all public access blocked. The portal reads the corpus only to compute aggregates.

## Decision

**The curated corpus is a proprietary asset. We share what it tells us, never the corpus itself.**

### 1. What the asset is, and is not

- **The asset:**
  - the curated corpus;
  - the vintage archive (section 4);
  - the derived insights;
  - the operation that keeps them current.
- **Not the asset:** the upstream observations. We never claim ownership of them, never restrict
  anyone's access to them, and always credit and link the original sources, so anyone who wants raw
  data can get it there.

### 2. Shared only as insight

Pages and APIs may expose:

- **Derived results** computed server-side for the site's own inputs: for example, how the current Kp
  or this week's closest pass compares with history.
- **Aggregates that describe the corpus:** record counts, coverage dates, freshness and ingest status
  (as `/api/status` does).
- **Charts and tables at presentation scale,** summarizing distributions rather than listing records.

They must not expose:

- **Downloads of the corpus or any table:** database files, CSV or JSON exports, or archives.
- **Row-level or bulk endpoints,** or paginated listings of records.
- **Query endpoints that accept arbitrary values** to rank against the corpus. Many such queries
  could reconstruct the distribution.

### 3. Storage and access

- The database lives outside any web root, in a private home folder, with file mode `600`.
- **Backups:** a private, versioned S3 bucket with all public access blocked. The server reaches it
  through a least-privilege instance role (infrastructure as code in deep-space-db `infrastructure/`).
- **Never committed:** database files are never committed to any repository.

### 4. The moat compounds through vintages

Because the current corpus can be rebuilt from public sources, the durable advantage is history the
sources do not keep. deep_space_db will keep an **append-only vintage archive**: timestamped
snapshots of values that sources revise, replace or drop, such as:
- provisional Kp before GFZ's definitive values;
- NOAA Kp forecasts;
- JPL close-approach predictions before refinement;
- the weekly NeoWs list;
- DONKI solar events;
- catalog counts.

Vintages are never overwritten. They fall under the same rules as the rest of the corpus, and they
cannot be recreated later by anyone, including us, if they are not captured at the time. Tracked as a
follow-up in deep-space-db.

### 5. The method stays open

The deep-space-db code (schema, ingest, normalization and rankings) stays public. Open methods earn
the scientific audience's trust, and they let readers check how a sentence on the site was derived.
The protection is the data, the vintages, the curation and the operation, not secrecy of method.

### 6. Licenses and attribution

- **Citation wherever it is used:** every page that draws on GFZ's Kp record cites the dataset
  (doi:10.5880/Kp.0001) and Matzka et al. (2021) and names the CC BY 4.0 license; NASA, JPL and NOAA
  are credited as sources.
- **Licenses permit this:** CC BY 4.0 has no share-alike term, and public-domain data carries no
  obligation to redistribute, so not redistributing the corpus is consistent with every upstream
  license. No restriction is placed on the upstream data itself.

### 7. Research publications are separate

Research findings published for verification (for example the Andromeda forecasts, with their data
and code) are deliberate, per-release publications. A release may include the specific data subset
needed to check its claim. It never includes the corpus.

## How to verify

For every pull request that touches the corpus, its APIs or its pages:

- [ ] No new route serves files from deep_space_db or returns records row by row.
- [ ] No new endpoint ranks or filters the corpus by caller-supplied values.
- [ ] New figures name their upstream sources (ADR-006); Kp figures carry the GFZ citation.
- [ ] No database or export file is added to any repository.

Periodically, from any machine:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://prabhusadasivam.com/deep_space_research.db                 # 404
curl -s -o /dev/null -w '%{http_code}\n' --path-as-is \
  https://prabhusadasivam.com/images/../../deep_space_db/deep_space_research.db                           # 400 or 404
```

## Consequences

**Positive**
- **Clear boundary:** the site's insights can grow without the asset leaking through it.
- **Stated moat:** the moat is named and compounding (vintages, curation, operation), not assumed.
- **Credibility:** sources stay credited and reachable, and methods stay open, which protects the
  site's credibility with scientists.

**Costs and risks**
- **No raw download from us:** readers who want raw data must go to the sources; we link them.
- **Insight-only collaboration:** collaborators cannot be handed the corpus casually. Any data-sharing
  agreement is a deliberate, separate decision recorded as its own ADR.
- **The moat depends on vintages:** until the vintage archive is running, a determined competitor
  could rebuild the current corpus from the public code and sources.
- **Disciplined API design:** API design must avoid convenient query parameters that would let
  callers reconstruct distributions.
