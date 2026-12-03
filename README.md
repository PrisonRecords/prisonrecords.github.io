# PrisonRecords / One More Day

[**Explore the map**](https://prisonrecords.github.io/map.html) · [Download offline ZIP](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v1/Legal-Map-Offline.zip) · [Build the Windows app](desktop/BUILD.md) · [Watch on TikTok](https://www.tiktok.com/@nomoreprisonforpr)

<!-- spanish-editions -->
**Español:** [La nueva película principal y la serie completa, con narración y subtítulos en español](es/README.md).
<!-- /spanish-editions -->

![PrisonRecords — One More Day](banner.png)

**Public records on prison contracts, payments and family spending across eight states.** This GitHub repository is the primary archive. Watch the films, inspect the supporting documents, and download the underlying records.

[**Film catalog**](films/README.md) · [**Evidence by state**](records/README.md) · [**Organizations and facilities**](records/organizations.md) · [**TikTok channel**](https://www.tiktok.com/@nomoreprisonforpr)

## One Private Prison Empire. Eight Governors. Follow the Money.

<a href="https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/cuts/empire/en.mp4"><img src="cuts/empire/en.jpg" width="245" alt="Eight governors and the LaSalle network"></a>

| TikTok | Full investigation · Investigación completa | 24 s |
| --- | --- | --- |
| English | [Watch · 4:58](https://www.tiktok.com/@nomoreprisonforpr/video/7715080012579310869) | [Short](https://www.tiktok.com/@nomoreprisonforpr/video/7715080206964280584) |
| Español | [Ver · 4:51](https://www.tiktok.com/@nomoreprisonforpr/video/7715080018329718037) | [Resumen](https://www.tiktok.com/@nomoreprisonforpr/video/7715080129357024564) |

[Watch in English · 4:58](https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/cuts/empire/en.mp4) · [Ver en español · 4:51](https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/cuts/empire/es.mp4) · [24-second cuts, captions and credits](cuts/empire/README.md)

What connects these eight states? Compare the contracts, filings and phone services, then see which four companies gave $5,000 each to Jeff Landry’s campaign.

## Follow a connection

[![LaSalle Corrections and eight states. Select the map to explore the records.](map-preview.png)](https://prisonrecords.github.io/map.html)

Choose a state, then open **Evidence for this link** to see what connects the records. A contract, a corporate filing and a payment each tell a different story. The governors view identifies officeholders. A line alone does not establish personal involvement or financial benefit.

- **Use it offline.** [Download the map](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v1/Legal-Map-Offline.zip), extract the whole ZIP and open `map.html`. Search 457 records and follow connections to the evidence. External publishers and TikTok require internet access.
- **Rebuild it.** Extract the [versioned source](https://github.com/PrisonRecords/prisonrecords.github.io/archive/refs/tags/map-v1.zip) and run `python tools/build_map.py Legal-Map-Offline.zip` from its root with Python 3.10 or later.
- **Edit the desktop map.** Follow the [Windows build guide](desktop/BUILD.md) with the [matching data and checksums](https://github.com/PrisonRecords/prisonrecords.github.io/releases/tag/map-v1).

## Watch the investigation

**Earlier TikTok editions** · [English · 4:34](https://www.tiktok.com/@nomoreprisonforpr/video/7715074480942419252) · [Español · 4:27](https://www.tiktok.com/@nomoreprisonforpr/video/7715074501268098324)

**Transcripts and sources** · [English · 4:34](films/main.md) · [Español · 4:27](es/films/main.md). Names, parties, votes and company payments, in date order.

[Full named vote](cuts/main-20261202/vote-record.md) · [Company and contribution records](cuts/main-20261202/money-records.json)

| Film | Watch | Evidence |
| --- | --- | --- |
| Earlier extended investigation | [TikTok](https://www.tiktok.com/@nomoreprisonforpr/video/7714850219514449153) | [Transcript & sources](films/feature.md) |
| LaSalle accounting-fee relationship | [Original MP4](https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/money-fee.mp4) | [Court record & qualifications](films/money-fee.md) |
| Union Parish: 25% accounting authorization | [TikTok](https://www.tiktok.com/@nomoreprisonforpr/video/7714926800089943317) | [Minutes, calculation & qualifications](films/union-quarter.md) |
| First six TikToks | [Original eight-state series](films/README.md#original-eight-state-series) | [State records](records/README.md) |
| Published TikToks | [Film catalog](films/README.md) | [Sources and available transcripts](films/README.md) |

<a href="films/money-fee.md"><img src="cover-money-fee.jpg" width="140" alt="LaSalle accounting-fee short"></a>
<a href="films/union-quarter.md"><img src="cover-union-quarter.jpg" width="140" alt="Union Parish accounting authorization short"></a>
<a href="films/money-quick.md"><img src="cover-money-quick.jpg" width="140" alt="Florida welfare short"></a>
<a href="films/history-quick.md"><img src="cover-history-quick.jpg" width="140" alt="Winn and Allen short"></a>

## Browse the public record

[Alabama](records/states/AL.md) · [Arizona](records/states/AZ.md) · [Arkansas](records/states/AR.md) · [Florida](records/states/FL.md) · [Georgia](records/states/GA.md) · [Louisiana](records/states/LA.md) · [Tennessee](records/states/TN.md) · [Texas](records/states/TX.md)

| Archive | Contents |
| --- | --- |
| [Financial data](ledger.csv) | 4,887 financial entries; inspect the record basis and original locator. |
| [Florida welfare subset](florida.csv) | 1,036 rows already included in the master financial data. |
| [Record catalog](cards.csv) | 457 people, places, organizations, records and findings. |
| [Connections](edges.csv) | 788 source-linked relationships. |
| [Document excerpts](records/evidence.md) | Ten public PDF excerpts with original source titles and page locators. |
| [Organization directory](records/organizations.md) | 133 published facility, agency and business entries, linked by stable record ID. |

[Data guide and state-filtered downloads](records/README.md) · [Union Parish monthly comparison (PDF)](Union.pdf) · [Petition (PDF)](Petition.pdf)

## What the records establish — and what they do not

- The March 31, 2025 LaSalle court order addresses personal jurisdiction and describes an accounting-fee relationship. It does not quantify the fee or member distributions and is not a liability verdict.
- The August 11, 2026 Union Parish motion authorizes a monthly transfer equal to 25% of a work-release accounting invoice. The twenty-participant calculation is hypothetical; actual invoices and execution remain unverified.
- The November 2024 Union Parish welfare-to-operations authorization is $320,890.53. A matching ledger entry after the usual $1,000 entry is not a bank trace or proof of the final payee.

Do not add every financial row: overlapping vouchers, checks and adjustments may describe the same transaction. Campaign receipts and organizational relationships alone do not establish personal income, a favor or a violation of law. The petition expresses proposed reforms separately from the supporting records.

## Maintaining the archive

[Changelog](CHANGELOG.md) · [Verification script](verify.py)

Keep original public URLs, page or transaction locators and stable IDs. Record material corrections. Before release, run `python verify.py` and inspect the changed file list and source documents. Do not publish private contact information, account numbers, unpublished testimony or identifying metadata.

Older video captions may still link to the previous GitHub Pages interface. Those links remain available for compatibility; the repository and film platforms are the primary destinations. No separate website, hosting service or domain is required.
