# Louisiana procurement screen: independent source review

Review date: December 3, 2026. Version: adaptive source review v2.

## What this evidence establishes

This screen describes report rows. It does not establish that more contracts were exempted from competition, deliberate threshold avoidance, favoritism, personal enrichment, or a causal effect of a particular law. Contract duration, report conventions, procurement method, exemptions and amendments must be resolved for such a finding. The screened vendors are public-record observations, not accused wrongdoers.

The 2025–2026 comparison is reproducible, but its meaning changes materially when contract duration is handled differently. The sensitivity table and limits are essential to interpreting the 22-versus-4 count.

## Source corpus and repaired extraction

All 34 downloaded Louisiana Office of State Procurement Act 87 monthly reports from January 2024 through October 2026 are now parsed: 234 PDF pages and 8,827 numbered source rows. The previous accepted corpus contained 22 reports and 5,757 rows. The repair recovers 12 omitted reports and 3,070 rows without substituting invented values.

Recovered report counts:

| Report | Source rows |
| --- | ---: |
| January 2024 | 262 |
| February 2024 | 210 |
| March 2024 | 227 |
| April 2024 | 314 |
| May 2024 | 300 |
| June 2024 | 324 |
| July 2024 | 210 |
| November 2024 | 174 |
| June 2025 | 337 |
| August 2026 | 210 |
| September 2026 | 257 |
| October 2026 | 245 |

The new extractor derives grid boundaries from each PDF page rather than assuming one page size and one fixed set of coordinates. It transforms rotated page coordinates, validates field headers, preserves every numeric source row label, and checks each report's unique label set against 1 through its final row. November 2024 displays rows in a nonnumeric order: all 174 labels are present, and the source order is preserved. An external marker column in later reports is distinguished from the numbered table using the actual row-number header.

The extraction uses the numbered column's own cell boundaries and the table's lower border, which accommodates the differing report layouts.

Every one of the 5,757 rows accepted by the prior parser matches the new extraction on agency code, agency name, contract ID, amendment field, vendor, type, start date, end date, approval date and amount. This includes all 2,266 report rows in the matched January–May 2025/2026 window. The two extraction implementations use the same PDF text engine but different geometry and row-boundary logic; this is a source-level cross-check, not a claim of wholly independent OCR engines.

All 26 matched band candidates were additionally inspected as exact PDF row crops with their source page and row references. Their listed funding components sum to their listed total amounts. Original parser and CSV hashes were rechecked unchanged. Original PDFs and prior derivatives were not edited.

“Complete” means every numbered row in these downloaded PDFs. It does not mean all Louisiana contracts, all amendments or all spending are present. The reports themselves state that some agency-specific contracts can be reported in later monthly reports.

## Exact screen

The unit is a numbered monthly-report row. A row is eligible when:

1. Contract type is exactly Consulting after case and surrounding-space normalization.
2. Its amendment cell is blank.
3. Listed total amount is positive.
4. Inclusive start-to-end duration is between 1 and 366 days.
5. Approval date falls within the report's calendar month.

The descriptive face-value band is at least $75,000 and less than $150,000. It uses the report's listed total amount. It is not a calculation of legally applicable annual value. A blank amendment cell does not establish that the entry is an initial award.

The primary matched comparison is January through May in both 2025 and 2026. Both windows are during Landry's term; this is not a before-Landry/after-Landry comparison. The recovered 2024 comparison is exploratory and was added after the original hypothesis.

| January–May window | All report rows | Consulting rows | Eligible rows | Face-value band rows | Listed band amount |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024, exploratory | 1,313 | 532 | 300 | 2 | $259,057.00 |
| 2025 | 1,154 | 485 | 287 | 4 | $394,088.50 |
| 2026 | 1,112 | 367 | 206 | 22 | $2,190,968.25 |

The 2025/2026 band shares are 1.393728% and 10.679612% of eligible report rows. These denominators include small, short engagements such as conference presentations and are not counts of legally comparable awards.

## Duration sensitivity changes the interpretation

| Definition | January–May 2025 | January–May 2026 |
| --- | ---: | ---: |
| Original face-value band, duration 1–366 days | 4 / 287 eligible rows | 22 / 206 eligible rows |
| Same band, restrict eligible durations to 365–366 days | 4 / 57 | 6 / 46 |
| Listed amount for that 365–366-day subset | $394,088.50 | $607,998.00 |
| Original screen, exclude exactly $75,000 | 3 band rows | 19 band rows |
| Original band rows with mathematical 365-day rate below $150,000 | 4 | 11 |
| Mathematical 365-day-rate band applied to all original eligible rows | 51 | 36 |

The mathematical rate is listed amount × 365 / inclusive duration. It is a sensitivity illustration, not a conclusion about the statute's annual-value rule, expected recurring spending or payment rates. A fixed project fee need not recur for a full year.

All four 2025 face-value band rows run 365 days. Only six of the 22 in 2026 run 365 or 366 days; the other 16 have shorter terms. Examples include a 31-day $81,225 assessment, a 58-day $77,300 video campaign, and 61-day $100,000 software support. This term mix makes the unqualified 22-versus-4 comparison unsuitable as evidence of newly exempt contracts.

Two 2026 rows list $149,999 for 365 days: January, Nicholls State University, contract 4400034508; May, Louisiana Department of Health, contract 2001018396. Their amounts are a concrete records-retrieval lead. Amounts alone do not establish how either contract was procured.

## Duplicates, amendments and award identity

All 26 band candidates have distinct nonblank agency/contract-ID pairs within their matched windows. Their numerator is not inflated by a repeated band ID in those windows.

The eligible denominator is not an award census. In 2026, two pairs outside the band are exact duplicates across all extracted substantive fields: February Board of Regents rows 208/210 and April LSU Health Sciences Center–Shreveport rows 94/96. Removing only those exact duplicates changes the 2026 denominator from 206 to 204, leaving the numerator at 22.

Other repeated IDs cannot safely be collapsed. Some university IDs are attached to different vendors and different purposes. Two 2025 Public Safety pairs have matching IDs, terms and amounts but different approval dates and capitalization. A 2026 Public Safety pair has matching ID/term/amount with differing vendor labels and approval dates. They need underlying contract records to resolve. Blank IDs appear in 43 eligible 2025 rows and 24 eligible 2026 rows; they must not be treated as one shared ID.

Blank amendment cells sometimes accompany explicit extension language elsewhere in the denominator. Examples include 2025 emergency-service extensions and a 2026 Health purpose referring to Amendment 1. None of the 26 band purposes contains an explicit amendment/extension signal, but this negative text check does not prove an initial award.

Five band IDs recur elsewhere in the full corpus as marked amendments, excluded by the screen:

| Initial screened entry | Later marked entry |
| --- | --- |
| Physical Therapy Board, 4400032199, $75,000 | May 2026: $12,000 amendment; purpose states total $87,000 |
| Thrive Academy, 2000923094, $100,000 | June 2026: $1,000 amendment |
| Workforce Commission, 2000991279, $100,000 | May 2026: $10,000 amendment and longer end date |
| Nicholls, 4400034508, $149,999 | March 2026: $0 amendment |
| Baton Rouge Community College, 4400035002, $80,000 | May 2026: $14,135 amendment and different start date |

Do not add every report amount as if all entries were fresh awards or payments. The report sometimes lists an amendment's increment, and the purpose may give a different cumulative total.

## Agency, timing and program mix

The 2026 band appears in January (10 rows), March (8) and May (4), with none in February or April. It spans 15 named agencies; the largest single agency contributes three rows. The four agencies represented in the 2025 band do not recur in the 2026 band. Consequently, the comparison does not hold agency or program mix constant.

Purposes include education, environmental analysis, insurance media, software, workforce programs, health IT, quality assurance and management consultation. These are not a measured private-prison contract series. They cannot be attributed uniformly to one governor's direction from the report alone.

Twenty-one of the 22 2026 band rows have starts before approval. One term ends before approval: January's 122-day Pono Ponoi consulting entry ends December 31, 2025 and is approved January 13, 2026. These are source observations requiring context, not findings of illegality.

The matched reports were submitted after their named months. January–May 2025 submissions range from February 25 through June 30, 2025; the 2026 equivalents run February 27 through June 29, 2026. Use approval dates and report labels consistently. A late report is not necessarily a late award, and a report's file date is not its expenditure date.

The source itself includes possible classification quirks—for example, the April 2025 Crawfish Promotion and Research Board row describes a soybean-industry research program. The review preserves the source label rather than guessing a corrected agency.

## What is required before a stronger finding

For selected contracts, obtain the signed contract and amendments, solicitation/RFP or other procurement-method record, exemption or sole-source justification if used, authority and approval chain, initial and revised maximum value, payment records, and the applicable period/value calculation. Any claimed related-party benefit separately requires verified entity identity, ownership, relevant official control and an actual financial link.

A name match, a round or just-below-threshold amount, or a blank amendment cell is not sufficient for those conclusions.

## Reproduction and files

The data files are [public_matched_candidates_v2.csv](public_matched_candidates_v2.csv) and [public_monthly_screen_v2.csv](https://github.com/PrisonRecords/prisonrecords.github.io/blob/b38fc9f53b9369c746f43a25fd41bab6db572f42/oversight/evidence/procurement/public_monthly_screen_v2.csv), alongside this methods report. They contain public agency/vendor/contract identifiers, types, amounts, dates, terms, report locations, source URLs and source hashes; no addresses, contact details or account metadata.

Raw source URLs follow https://checkbook.la.gov/Reports/Act87/YYYY_MM_Act87Report.pdf. Direct sources for the matched band:

- [April 2025 report](https://checkbook.la.gov/Reports/Act87/2025_04_Act87Report.pdf), pages 6 (rows 222–223).
- [May 2025 report](https://checkbook.la.gov/Reports/Act87/2025_05_Act87Report.pdf), pages 2 and 4 (rows 75, 175).
- [January 2026 report](https://checkbook.la.gov/Reports/Act87/2026_01_Act87Report.pdf), pages 1–5.
- [March 2026 report](https://checkbook.la.gov/Reports/Act87/2026_03_Act87Report.pdf), pages 1, 4–7.
- [May 2026 report](https://checkbook.la.gov/Reports/Act87/2026_05_Act87Report.pdf), pages 1–3 and 6.

The monthly CSV records every source PDF's SHA-256. The output-hash manifest is an audit aid, not a substitute for the source documents.

