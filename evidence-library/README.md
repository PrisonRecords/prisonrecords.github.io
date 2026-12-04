# Public evidence library / Biblioteca pública de evidencia

**[Current evidence ZIP](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v2/PrisonRecords-Evidence-v2.zip) · [Five new investigations](../INVESTIGATION.md) · [Search all records](https://prisonrecords.github.io/records-search.html)**

The current map contains 581 cards and 923 connections. The tables in this folder preserve the December 3 edition.

Start with the [English course](../canonical/en/README.md) or [curso en español](../canonical/es/README.md). This library preserves the broader evidence even when a short film uses only a few records.

## 10 topic bundles / 10 temas

| Part | English | Español |
|---|---|---|
| 1 | [Every Dollar](../canonical/en/01/README.md) | [Cada dólar](../canonical/es/01/README.md) |
| 2 | [Is It Bribery or Business?](../canonical/en/02/README.md) | [¿Soborno o negocio?](../canonical/es/02/README.md) |
| 3 | [The Shadow LLC](../canonical/en/03/README.md) | [La LLC en la sombra](../canonical/es/03/README.md) |
| 4 | [The Governor: Jeff Landry](../canonical/en/04/README.md) | [El gobernador: Jeff Landry](../canonical/es/04/README.md) |
| 5 | [Who’s Watching?](../canonical/en/05/README.md) | [¿Quién vigila?](../canonical/es/05/README.md) |
| 6 | [The President: Donald Trump](../canonical/en/06/README.md) | [El presidente: Donald Trump](../canonical/es/06/README.md) |
| 7 | [ICE: Follow the Money](../canonical/en/07/README.md) | [ICE: Sigue el dinero](../canonical/es/07/README.md) |
| 8 | [Trump vs. Musk](../canonical/en/08/README.md) | [Trump contra Musk](../canonical/es/08/README.md) |
| 9 | [CoreCivic: The Prison Business](../canonical/en/09/README.md) | [CoreCivic: El negocio penitenciario](../canonical/es/09/README.md) |
| 10 | [The Whole System: Follow the Money](../canonical/en/10/README.md) | [El sistema completo: Sigue el dinero](../canonical/es/10/README.md) |

Topic source bundles: [JSON](topics.json) · [CSV](topics.csv). Bundles are starting references; the films and their source notes provide the reviewed claim-by-claim explanation.

## Explore and download

- [Source documents](sources.csv) and [claim-specific aliases, locators and limits](source-aliases.csv).
- [Entities and map nodes](entities.csv), [labeled relationships](edges.csv) and [reported financial records](records.csv).
- [Underlying public evidence files](FILES.md), [file inventory](evidence-files.csv), [coverage reconciliation](coverage.csv), [earlier films](media.csv).
- [Indices by entity kind, recorded state, topic and source collection](indices.json).
- [Data bundle](library-data.zip), [schemas and counting rules](schema.json), [audit](audit.json), [checksums](FILES.sha256).
- [Existing interactive map](../map.html), [record index](../records/README.md), [Louisiana](../records/states/LA.md), [Tennessee](../records/states/TN.md).

## December 4 Governor supplement

[Plain-language guide](../governor.html) · [Rule comparisons CSV](../governor-rules.csv) · [Annual UST income CSV](../governor-income.csv) · [Supplement JSON](../governor-data.json). The updated online map uses the root cards and edges CSVs. This evidence-library bundle is the preserved December 3 snapshot, not an extra set of transactions.

## What the counts mean

The inherited public tables contain 4,887 financial rows, 457 map nodes and 788 connections. Rows include checks, invoices, payment groups, vouchers and adjustments. They cannot be added into one spending or profit total. Florida subset downloads are views of existing IDs, not new events.

**Louisiana and Tennessee have relevant evidence even though the inherited financial table has zero state-coded rows for them.** Campaign contributions, ownership disclosures, laws, contracts, audit findings and payments need separate record types. Their source cards and companion documentation remain linked.

The retained-corpus reconciliation is `partial_denominator_unknown`. This release does not claim that the complete retained corpus has been reviewed or exported. Public file hashes are a file inventory, not a count of distinct underlying records or money events.

Legacy edges without direct citations may be navigation, comparisons or references to node evidence. They remain marked as unclassified; no payment is inferred from a line. Blank locators flagged in the audit require a record-specific reference. They are not silently treated as verified.

## Preservation and corrections

Baseline commit: `6a39cf96ddd5a092877117df22ffcc87d24efc2e`. Old ledger IDs, source links, evidence and videos are preserved. New aliases qualify their original unit so identical short keys cannot overwrite one another. [Migration rules](MIGRATION.md) preserve the protected TikTok posts.

En español: los documentos, los archivos, las filas financieras y los hechos económicos son cosas diferentes. Una donación a un comité no equivale a ingreso personal; una autorización no equivale a dinero pagado. Los enlaces muestran tanto la evidencia como sus límites y las preguntas pendientes.
