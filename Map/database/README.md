# Search the evidence in one file

[Issue index · Search conflicts, criminal cases and money flows](https://prisonrecords.github.io/Map/database/issues/)

[Louisiana oversight · Who gets a second chance?](https://prisonrecords.github.io/Map/oversight/) · Filter by dataset_id = louisiana_oversight.

[Review the 580 relationships without direct citations](relationship-review.json) · 121 are navigation links, 29 are comparisons or recorded gaps, 272 describe authority and 158 cover other subjects. In 532 cases a related node has a source. The review keeps those sources separate until the link itself can be verified.

[Download prison-records.sqlite](prison-records.sqlite) · [Build manifest](build-manifest.json) · [Example queries](queries.sql) · [Return to the investigation](https://prisonrecords.github.io/)

Open the database in a SQLite client. Start with `claims_with_receipts` to read claims beside their documents, `cited_relationships` to follow named connections, or `questions_by_custodian` to find the next record required.

[How the money moved](https://prisonrecords.github.io/Map/money-trails/index.html) adds 48 source-linked summaries. In the claims table filter dataset_id by money_trails. Each summary may include several accounting measures, which are kept in the text.

## What is inside

| Table or view | Contents |
|---|---|
| `nodes`, `relationships` | The current map, original IDs and relationship types |
| `financial_entries` | The ledger's dated entries, account names and original accounting bases |
| `claims_with_receipts` | The presidential-election, COVID, political-event, enforcement, health-emergency, policy-finance, recurring-finance and supplemental war/WTC/Iran financial claims with source links and locators |
| `evidence_questions` | Observed evidence, requested records, custodians and reopening routes |
| `documents`, `citations`, `source_captures` | Document identities, claim-specific page references and available capture hashes |
| `dataset_counts`, `raw_rows` | Input filenames, current counts and every original imported CSV row |

The build manifest names every included table and records its file hash. Original PDFs remain linked from their citations. The preserved December 3 evidence-library edition is outside this current index.

Claim amounts retain an explicit `unit` in both `claims` and `claims_with_receipts`. Supplied shares and percentages remain shares and percentages. For older rows without a unit, `financial_amount_usd` identifies USD; otherwise an explicit currency supplies the unit. Unknown units stay blank. Original imported rows remain available in `raw_rows`.

## Issue filters

[Award decisions](issues/#outcome=decisions) · [Offer counts](issues/award-counts.csv) · [Prime contracts](issues/prime-checks.csv) · [Powerus and investors](issues/#outcome=powerus) · [Series XVI sales](issues/series-xvi-sales.csv) · [Current priorities](issues/#outcome=priorities) · [Air Force obligations](issues/tandem-actions.csv) · [Catahoula fund checks](issues/catahoula-control.csv)

[Follow the money](issues/#outcome=follow) or query issue_schedule for dated entries, source links and limits.

The issue_index view combines brief findings with their topics, actors, legal status and next evidence check. The outcome, authority and effect fields identify the decision after a finding and any other consequences. [Review decisions against prosecution or punishment](issues/#outcome=stopped). Use issue_evidence to recover original citations. The records_without_issue view lists unreviewed claim, question and ledger records. [Card guide](issues/README.md)

## Rebuild

Python 3.10 or newer; no additional packages:

```sh
python Map/database/build.py --repo . --output Map/database/prison-records.sqlite --source-index "Map/Source registers/map-source-links.csv" --require-all
python Map/database/issues/render.py
```

The builder reads the explicitly listed public CSVs, retains original IDs and rows, and writes a fresh database and manifest. The optional `--source-index` argument refreshes the map's source-register export from current citations. Without it, the input checkout is read only.

Publication builds use `--require-all` so an omitted research register stops the build. For a staged copy without `.git`, also pass `--source-commit` and `--source-tree` with the complete commit and tree hashes of the source revision. The manifest records that snapshot identity alongside the hash of every imported file.

Each build checks database integrity, foreign keys, endpoint references, imported counts, exact row roundtrips and an independent reopen. It also checks that the inputs did not change during the build.






## This edition

| Included records | Count |
|---|---:|
| Map items | 7,764 |
| Typed relationships | 10,439 |
| Financial entries | 4,887 |
| Source-located claims | 2,193 |
| Evidence questions | 57 |
| Citation occurrences | 41,033 |
| Reviewed issue cards | 114 |
| Links from cards to records | 284 |
| Source-capture records | 920 |

[Input hashes and build checks](build-manifest.json) · [Example SQL queries](queries.sql)
