# Evidence and data

[**Explore the map**](https://prisonrecords.github.io/map.html) · [Download offline ZIP](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v2/Legal-Map-Offline.zip) · [Build the Windows app](../desktop/BUILD.md) · [Watch on TikTok](https://www.tiktok.com/@nomoreprisonforpr)

[Archive home](../README.md) · [Films & sources](../films/README.md)

## Browse by state

Counts describe the existing CSV, not complete state spending. Three states have source cards but no state-coded financial rows in this CSV.

| State | Financial rows | Index | Filtered CSV |
| --- | ---: | --- | --- |
| Alabama | 88 | [Documents & notes](states/AL.md) | [CSV](by-state/AL.csv) |
| Arizona | 0 | [Documents & notes](states/AZ.md) | — |
| Arkansas | 10 | [Documents & notes](states/AR.md) | [CSV](by-state/AR.csv) |
| Florida | 4,697 | [Documents & notes](states/FL.md) | [CSV](by-state/FL.csv) |
| Georgia | 76 | [Documents & notes](states/GA.md) | [CSV](by-state/GA.csv) |
| Louisiana | 0 | [Documents & notes](states/LA.md) | — |
| Tennessee | 0 | [Documents & notes](states/TN.md) | — |
| Texas | 16 | [Documents & notes](states/TX.md) | [CSV](by-state/TX.csv) |

## Browse by facility, agency or company

[Organization directory](organizations.md) · [PDF evidence catalog](evidence.md)

## Master downloads

| File | Rows | Use |
| --- | ---: | --- |
| [ledger.csv](../ledger.csv) | 4,887 | Read basis, URL and locator before using dollar amounts. |
| [florida.csv](../florida.csv) | 1,036 | Subset already included in ledger. Preserve negative adjustments. |
| [cards.csv](../cards.csv) | 581 | People, places, organizations, notes and findings. |
| [edges.csv](../edges.csv) | 923 | Join from/to IDs to cards; inspect label, dates and sources. |

Import as UTF-8 and preserve IDs as text. State files are derived views, not extra transactions. Coverage varies by year and jurisdiction. A voucher and a check can describe the same payment; summing all rows can double-count money. Campaign receipts alone cannot establish personal income or a favor. An authorization is not proof of payment.

Run the repository verifier before publishing corrections. Keep original source locators and stable IDs.
