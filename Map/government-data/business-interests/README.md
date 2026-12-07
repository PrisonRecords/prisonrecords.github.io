# Business interests and legislation

The [explorer](index.html) connects roster seats and executive offices to dated disclosures, company structures, recorded votes and sponsored bills. The [evidence map](../../map.html) includes the source and locator on each new relationship. The snapshot date is December 6, 2026.

## Reading the graph

An observation records one reported name, the office attached to the filer, the holder or household attribution, the type of relationship, the year, and the source location. Multiple observations can describe the same business in different schedules, years or amendments. The map groups these by official, normalized business name, relationship and holder. A holder recorded as unspecified means the source did not mark an owner. A spouse, a joint interest and an unallocated household interest have separate labels.

Across officials we compare names after removing punctuation, spaces and differences in capitalization. This can miss spelling variants, subsidiaries and undisclosed beneficial owners. Shared names lead to separate nodes unless independent records support the identity. Counts of LLCs refer to distinct reported names. Brokerage providers and named reporting vehicles are counted separately for the congressional comparison. A company nested under an investment vehicle in a House schedule is connected to that vehicle as reported. An explicit agreement can also establish a legal ownership link. The graph distinguishes these cases.

## Sources and coverage

| Source | Material reviewed | Limits |
| --- | --- | --- |
| U.S. House Clerk | 480 original filings linked to 438 nonvacant roster positions. 444 electronic filings, with selected visual review of scanned pages. | Annual records, amendments and dated supplements vary by filer. Review concentrates on assets, earned income and positions. The initial electronic pass left 27 filers with unresolved scans. A follow-up checked selected pages in 31 scanned originals and used available OCR across 34 of the 36 scans. Handwritten schedules still have gaps. The [filing register](house-filings.csv) gives the individual document and review status. |
| U.S. Senate | All 100 senator profiles checked against the federal crosswalk. 96 had a SenateFiles annual largest-holdings table. | The displayed table covers up to 25 holdings per profile. Additional annual-report rows come from the site’s Money map table. A complete archived eFD printout was independently checked for Alaska Senator Dan Sullivan. A missing table, or no retained LLC row, provides no evidence about other schedules. Secondary transcriptions are identified at the observation level. |
| Executive officials | OGE annual and nominee filings, ethics agreements and line-linked ProPublica transcriptions. | Separate dates are recorded for the office, report and outside position. A position reported as present applies on the filing date. Cross-checks against another dated original retain the earlier source. Part 1 lists positions and does not establish ownership percentages. |
| Louisiana, Tennessee, Alabama and Florida | State ethics forms, with direct document or section links. Florida comparisons check name and year against the original form and locate the matching name in the relevant section. | Review depth and dates vary by state and seat. Alabama filings frequently attribute interests to a household without identifying an individual. Some Louisiana sources are from earlier years. |
| Arizona and Georgia | Dated Arizona controlled-business disclosures, 261 Georgia state financial disclosure reports covering calendar years 2024 and 2025, and Georgia legislative biographies. | The report or filing year accompanies each record. A historical role requires later evidence to establish continuity. |
| Arkansas and Texas | Chamber biographies and specific linked records, including a state lease and legislative council minutes in Arkansas and a historical governor's filing in Texas. | Biographies describe selected roles and companies. A biography screen can be complete while asset disclosure coverage remains open. |
| Historical national index | A state-legislator employer and business-interest index assembled by the Center for Public Integrity from the 2015 cohort. | Inclusion requires matching state, chamber, district and multiple name tokens. The archived descriptions often leave ownership and household allocation unspecified. |

The full roster includes eight state legislatures, their governors, the entire U.S. Senate, 435 voting House seats and six House delegate or resident commissioner seats. Executive coverage includes selected federal and state offices from the project's oversight register, with unresolved officeholder or filing status shown. Seat identities and terms retain their roster basis. The roster includes vacant seats. A missing observation means this register has no retained row for that seat in the covered sources. Compiled rows omit dependent-child observations, generic residence descriptions and address-like labels.

## Legislative review

The reproducible screen uses the 119th Congress GovInfo BILLSTATUS data for H.R. and S. bills through December 6, 2026. It joins the primary sponsor's Bioguide identifier to the roster. It compares bill titles and available Congressional Research Service summaries to exact displayed business names and ten pairs of sector terms. The company-side term must appear in a disclosed name and the bill-side term must appear in the legislative record. The screen excludes generic account-provider and reporting-vehicle relationships. For each topic lead the data include the matched disclosures, sponsor's total bills and available summaries, and how many bills sponsored by other mapped members of the same party and chamber mention the same legislative topic. A single bill is counted once per sponsor.

These rules miss indirect connections, amendments, unnamed subsidiaries, activity in committee and sectors absent from the dictionaries. The separate case reviews read legislative text and financial records, and can include a vote on someone else's bill. They distinguish dates, named recipients, broad sector effects and evidence of a personal benefit. The automated share measures topic overlap. Personal gain and legislative intent require independent evidence.

[Observations](observations.csv) · [Office coverage](coverage.csv) · [Individual source checks](source-checks.csv) · [House source filings](house-filings.csv) · [Bill counts, terms, results and archive checksums](legislative-screen.json) · [Full data](data.json)

To reproduce the bill screen, download the two GovInfo archives whose URLs and SHA-256 hashes appear in the output JSON. Save them as hr.zip and s.zip in the same directory. From this checkout run `python screen_bills.py /path/to/archives` with Python 3 and lxml installed.

## Original filings and access coverage · December 7, 2026

The register records 769 changed coverage entries among 1,880 roster rows. The change log retains each prior source and status. A jurisdiction-wide access rule, an unnamed office, a matched filing and a transcribed schedule each carry a different status. The federal register identifies 49 originals across 22 executive or nominee rows. Its 330 selected entries are schedule appearances. Repeated names, transaction ranges, positions, vehicles and amendment appearances cannot be summed as distinct companies or net gains.

[Custodians and access rules](jurisdiction-access-register.csv) · [State original reviews](state-original-register.csv) · [Georgia archive request locators](georgia-original-locators.csv) · [House scan hashes](house-scan-originals.csv) · [Federal form register](federal-schedule-register.csv) · [Federal schedules and ranges](federal-schedule-lines.csv) · [Coverage changes](coverage-changes-20261207.csv)

**Español.** Cada fila conserva el cargo, el período y la fuente. Un asiento sin titular identificado, una barrera de acceso y una declaración revisada tienen significados distintos. Los nombres repetidos en anexos y enmiendas no prueban el número de empresas ni su propiedad efectiva.
