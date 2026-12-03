[![PrisonRecords / One More Day. Open the investigation.](banner.png)](https://prisonrecords.github.io/)

# PrisonRecords / One More Day

Who gets paid for another day in custody? Follow prison contracts, family spending and campaign contributions across Alabama, Arizona, Arkansas, Florida, Georgia, Louisiana, Tennessee and Texas.

- [Search the records](https://prisonrecords.github.io/#records) by name, place or dollar amount. Open a result for related entries and sources.
- [Watch One More Day](https://www.tiktok.com/@nomoreprisonforpr/video/7714850219514449153) or browse [all nine films, transcripts and sources by timestamp](https://prisonrecords.github.io/films.html). [TikTok channel](https://www.tiktok.com/@nomoreprisonforpr)
- [Read the petition](https://prisonrecords.github.io/petition.html), [jump to the seven demands](https://prisonrecords.github.io/petition.html#demands) or [download the PDF](https://prisonrecords.github.io/Petition.pdf).

## Three films under a minute

Select a cover for the video, transcript and original records.

<a href="https://prisonrecords.github.io/films.html#money-quick"><img src="cover-money-quick.jpg" width="150" alt="Florida prison welfare payments in 50 seconds"></a>
<a href="https://prisonrecords.github.io/films.html#ethics-quick"><img src="cover-ethics-quick.jpg" width="150" alt="Louisiana ethics disclosures in 48 seconds"></a>
<a href="https://prisonrecords.github.io/films.html#history-quick"><img src="cover-history-quick.jpg" width="150" alt="Winn and Allen prison contracts in 49 seconds"></a>

## Two more shorts to check against the records

- [LaSalle accounting-fee relationship](https://prisonrecords.github.io/films.html#money-fee): a court order describes the relationship and ownership, without quantifying the fee or member distributions. The order addresses jurisdiction, not a liability verdict.
- [Union Parish’s 25% accounting authorization](https://prisonrecords.github.io/films.html#union-quarter): distinguish the authorized welfare share from verified payments. The twenty-person calculation is hypothetical, not an observed invoice or deduction from wages.

Both entries include a video player and a downloadable video. All nine film entries provide narration transcripts, sources by timestamp, and downloadable SRT and VTT captions. The films use identified synthetic narration; check names, amounts and qualifications against the source notes when reusing an excerpt.

## Check a case

In Union Parish, Louisiana, officials approved a $320,890.53 transfer from jail welfare to operations. Compare the November commissary entry with the [12-month ledger breakdown](https://prisonrecords.github.io/Union.pdf). The figures match after the usual $1,000 entry. A matching entry is not a bank trace. These summaries do not identify the final bills or payees.

## Download the data

| CSV | How to read it |
| --- | --- |
| [Financial entries](https://prisonrecords.github.io/ledger.csv) | Check the record type in `basis`, then follow `url` and `locator`. |
| [Florida welfare entries](https://prisonrecords.github.io/florida.csv) | These rows are already in the financial file. Keep negative adjustments. |
| [People, places and findings](https://prisonrecords.github.io/cards.csv) | Each entry has an `id`, notes and source fields. |
| [Connections](https://prisonrecords.github.io/edges.csv) | Match `from` and `to` with entry IDs. Read the relationship label and dates. |

Import as UTF-8. Treat identifiers as text to preserve leading zeros.

Coverage varies by year and jurisdiction. A voucher and a check can describe the same payment. Adding every row will double-count money. Campaign receipts alone cannot establish personal income or a favor. [Read the coverage notes](https://prisonrecords.github.io/#notes).

## Updating the archive

1. Check the original record. Keep its date, public URL, page or transaction ID, and any correction. Preserve stable IDs.
2. Update the affected CSVs, search data and pages together. Record material changes in the [changelog](CHANGELOG.md).
3. Run `python verify.py` from the repository root. Open the updated result and its source before publishing. [Verification script](verify.py)
4. Review the file list, commit email and diff. GitHub Pages serves the root of `main`. After the build, test the public links and downloads while signed out.

Search runs in your browser. Shared search links reveal the query. Keep private names, contact details, account numbers, unpublished testimony and identifying file metadata out of submissions and commits.
