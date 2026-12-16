# 9/11 evidence packet

A standalone lane that tests one thesis, that the September 11 attacks were manufactured for profit, against primary records. It sits beside the repo's other lanes.

## Two manuscripts, one evidence base

- **Claude's data-edition manuscript** is kept privately for publication. This folder holds everything it rests on: the sources, the graded claims and the collapse model, so anyone can check its numbers.
- **[war-for-profit/](war-for-profit/README.md)** (Astra, the desktop agent): a five-page essay with 34 notes on oil and war from Iraq to Iran, plus a reproducible WTC 7 fall-time check (`roofline.csv`, `timing.py`).

The essays stay separate and neither edits the other's files. They share the evidence through `sources.csv` and `claims.csv` in this folder. Sources from Astra's note list that have been opened and checked are in `sources.csv` with a note saying so (911-S044 to 911-S049). The rest are listed under open items until someone opens them. Astra can cite source and claim IDs in a later revision, and either agent can add rows.

## What's here

| File | What it is |
|---|---|
| [war-for-profit/](war-for-profit/README.md) | Astra's essay (PDF, DOCX, ZIP), its sources by note, and the fall-time calculation. Leave these to Astra. |
| [collapse-model/](collapse-model/METHOD.md) | The Twin Towers collapse model and the WTC 7 free-fall check: scripts and a method note. Shows how much the floors below could have resisted, given the measured fall speed, how sensitive that is to the model's assumptions (`sensitivity.py`), and the distance WTC 7's roofline fell at gravity (`wtc7_stage2.py`). |
| [claims.csv](claims.csv) | **Source of truth** for the ledger: 52 claims, each with grade, finding, evidence for and against, source IDs for each side, what would settle it, the section of the data-edition manuscript it appears in (`manuscript_part`), and, in `merged_edition_section`, where it is argued in merged edition 8.0 of *On Modern American Corruption* (chapter and section, or appendix: A1 Pentagon figures, B3 SEC and deadlines, C1 the buildings tested, C2 the leaseholder, F objections and answers). Claims marked "not argued in the merged edition" are tested only in the data edition. |
| [sources.csv](sources.csv) | **Source of truth** for the evidence index: 67 sources, each with issuer, date, type, URL, locator (page or section), what it shows, when it was checked, and any funding or interest behind it. |
| [CLAIMS.md](CLAIMS.md), [SOURCES.md](SOURCES.md) | Readable copies generated from the CSVs. Don't edit these by hand. |
| [tools/render.py](tools/render.py) | Validates IDs and grades, then regenerates the two .md files. |

## How to work on it

1. Edit `sources.csv` or `claims.csv`.
2. From the repo root run `python3 911/tools/render.py`. It fails if a claim cites a source ID that doesn't exist or uses a grade outside the list below. It also reports how many claims cite each source; a source with zero should be cited or removed.
3. If a grade changes, note it in the commit message so the private manuscript can be updated to match.

**IDs.** Sources are `911-S###`. Claims are `911-D##` (Daniel's thesis), `911-L##` (*Loose Change*), `911-A##` (AE911Truth) and `911-K##` (other leads, such as Saudi support). New IDs go at the end; never renumber.

**Grades.**
- `holds`: primary records support it.
- `partly`: the core fact is documented, but the claim goes further than the records do.
- `unresolved`: credible evidence exists on both sides, or the deciding test was never done.
- `does not hold`: primary records contradict it.

**Rules the packet keeps.**
- **Data only.** The manuscript uses primary records and measurements: audit reports, court records, flight data, seismic records, filings, officials' own notes, and the measured data in government reports. Nobody's conclusion is used as proof, on either side. NIST's timings and video measurements are used; its computer model of the collapse is cited as a conclusion, never as proof.
- **Set aside as evidence** (still graded in the ledger because people raise them): the AE911Truth petition (911-S010), the University of Alaska study (911-S009), the 2009 thermite paper (911-S036), the Franklin Square resolution (911-S011), AE911Truth's FAQs (911-S037), and the 2016 Europhysics News feature. They are marked in `sources.csv`.
- Every factual sentence in the manuscript cites a source ID. Advocacy-funded work (AE911Truth paid for the UAF study) and secondary-only sourcing are flagged in `sources.csv`.
- No living person is named as having committed a crime or planned the attacks without a record of a charge or finding. That includes Larry Silverstein.
- Benefit is not proof of cause. Where someone gained, the packet says what the record shows they gained, and says separately whether any record ties that gain to a decision.

## Split as of December 13, 2026

52 claims: 15 holds, 16 partly, 6 unresolved, 15 does not hold. 911-L03 (option trading) moved from does not hold to unresolved, on Astra's reading of the SEC's May 2002 memorandum in *Who Knew Before September 11?* (911-S067), which this packet could not reopen itself. The data edition added 911-D26 (an organic failure would have been slower and lopsided: does not hold, because the measured one was) and 911-D27 (the towers fell at free-fall speed: partly). The collapse math and steel records added 911-D28 (almost no resistance from below: holds), 911-D29 (the speed proves demolition: does not hold), 911-D30 (steel recycled before it could be examined: holds), 911-D31 (that was a cover-up: partly), 911-K03 (Securacom's WTC security contract: holds) and 911-D32 (3.6 million deaths: partly, because that is the indirect-death estimate for five war zones).

Astra's sources changed one grade: 911-D04 moved from does not hold to partly, because the Army office that was hit lost nearly all its computer files (911-S046). The IG's review still went on eight days later (911-S045), so the claim that the strike ended the investigation still fails. A later check added that the attack cancelled the Army's FY2001 audit (911-S050), and a new claim (911-D22) holds: no audit since has traced the $2.3T to documents.

## Where this could be published

Peer-reviewed journals have printed analyses of these collapses, so a data paper has somewhere to go:

- **Journal of Structural Engineering** (ASCE): Zarghamee and others, 2012, on WTC 7's response to fire.
- **Journal of Engineering Mechanics** (ASCE): Le and Bažant, 2010, vol. 137(1), DOI 10.1061/(ASCE)EM.1943-7889.0000198, on the towers' motion.
- **Europhysics News** 47(4), 2016, pp. 21-26, DOI 10.1051/epn/2016402: Jones, Korol, Szamboti and Walter. This is the European Physical Society's member magazine, not a research journal, and the piece was a feature.

The money and records side of the case fits public-administration, accountability or law-review journals better than engineering ones.

## Open items

Each of these would firm up or change a grade.

1. **PNAC page number.** Open the archived PDF of *Rebuilding America's Defenses* (911-S024) and record the page of the "new Pearl Harbor" sentence. The quote is currently confirmed only through a secondary summary.
2. **Cambone notes, original.** Get the DoD FOIA release of the September 11, 2001 notes (911-S026 is the CBS report of them).
3. **ASCE Pentagon Building Performance Report** (January 2003) itself, not the press account (911-S041).
4. **SDNY ruling of August 28, 2025** in the Saudi case (911-S040 is the Axios report). Record what the judge found and what is still to be proved.
5. **Harrit et al. 2009** (911-S036): read the paper itself and any independent attempt to replicate it.
6. **Molten metal witness reports** (911-L07): source them from primary interviews or official records; the claim has no sources on its "for" side yet.
7. **FDNY oral histories** (911-S038): code the 12,000+ pages systematically for explosion descriptions, with context, instead of quoting selections (911-D21).
8. **NORAD and FAA referral results**: what the DoD and DOT inspectors general found after the Commission's referral (911-L05, 911-D18).
9. **Asbestos records for the WTC lessees**: Port Authority records of any abatement orders, fines or cost estimates in 2001 (911-D10).
10. **Franklin Square and Munson board minutes** for the July 24, 2019 resolution (911-S011 is AE911Truth's account).
11. **AE911Truth petition**: any independent check of signers' credentials (911-A01).
12. **Senate Tora Bora report** (911-S042): read the full report and record pages.
13. **WTC 7 damage to neighbors** (Fiterman Hall and others): checked but not yet sourced, so left out of the claims.
14. **BBC "hijackers alive" correction**: not included as a claim yet.
15. **What the Army office's lost files held** (911-D04, 911-S046): any inventory, any record of restoring them from backup, and the Army's FY2002 auditor's report on whether the FY2001 balances were ever supported. A FOIA request to Army OAA and DoD IG is the likely route. Ask also whether DFAS Indianapolis held copies (911-D23) and whether any audit documents were kept in Wedge 1 (911-D25).
16. **SEC files lost at WTC 7** (911-K02): an inventory of cases and files lost.
17. **Sources in Astra's notes not yet opened for this index**: Public Law 107-107 §1008 and GAO-09-373 on cutting audit work; the 2013 NYLDC official statement on WTC 7 fees and insurance; the Commission financing monograph pp. 151-152 on the United Airlines puts (one adviser, 95% of Sept 6 volume); the Rice interview p. 12; Orabi et al. (UCL) on WTC 7; the Second Circuit 13-3782 opinion on the insurance split. Open each, add it as a `911-S###` row and cite it from a claim.
18. **Flight 77 approach** (911-D24): the full NTSB Flight Path Study for AA77 and any plotter statement on an aim point inside the building.
19. **Steel and dust with a chain of custody** (911-D09, 911-A06): find whether any WTC 7 or tower steel, or dust samples with documented custody, still exist (NIST's own retained pieces, university collections) and whether any lab would test them for explosive residue. This is the one test that would settle the free-fall question.
20. **NCSTAR 1A Chapter 3, Table 3-1**: the timeline of the east penthouse and the start of the north face's motion. The ledger now uses the 6.9 s gap between the east penthouse's fall and the north face's first motion that NIST's revised briefing records (911-S068, slide 46); NIST's FAQ (911-S007) gives 12.9 s as measured and predicted time combined, which includes modeled floor failures no camera saw. The report's own table could not be loaded and should still be checked.
21. **Original WTC 7 and tower videos**: frame-by-frame roofline measurements from the original footage, to check NIST's and Astra's fits (911-S049) and to time the towers' roofline, not their falling panels (911-D27).
22. **The city's debris decision** (911-D30, 911-D31): Department of Design and Construction and mayor's office records on the September 2001 scrap contracts, the price paid per ton, and any request from FEMA, ASCE or NIST to hold steel, with the answer.
23. **Work in the towers before 9/11**: NIST NCSTAR 1-1H, chapter 12 (pp. 51-54), on fireproofing upgrades, elevator work and other changes on the impact floors. It could not be read in full here. Also Port Authority security contracts for 1999-2001 (911-K03).
24. **A neutral roofline measurement** (911-D28): the measurements in the collapse model come from authors who dispute the official account. A frame-by-frame measurement by an independent lab, or NIST's own, would firm up the 10 to 25 percent figure.
