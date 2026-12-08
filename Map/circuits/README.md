# Politician Money-Circuit Finder (`FEC.gov` + `IRS Form 8872` + `USAspending.gov` + `PrisonRecords`)

- **Interactive Web Tool:** [Open Politician Money-Circuit Finder](index.html)
- **Primary Verified Circuits CSV:** [Verified-Politician-Contractor-Circuits-20261207.csv](Verified-Politician-Contractor-Circuits-20261207.csv)
- **Local CLI Engine (`F:`):** `F:/Work/Research/Legal/Louisiana/circuit_finder_20261207/Find-PoliticianCircuit.cmd "<Politician Name>" [--live-usaspending]`

## Scope & Methodology

Cross-indexes `39,446,135` streamed 2025–2026 FEC Schedule A receipts (`indiv26.zip`), `884,324` 2024–2026 PAC-to-candidate and Schedule E Independent Expenditure filings (`pas224.zip` + `pas226.zip`), `332,508` committee-to-committee and Joint Fundraising Committee (`JFC`) transfers (`oth26.zip`), `IRS Form 8872` Section 527 disclosures, `OGE Form 278e` personal financial disclosures, `$19.63 billion` in sampled DHS/ICE/DOJ awards across 15 detention, transport, telecom, medical, and surveillance contractor families (`USAspending.gov`), and `6,383` state/parish `PrisonRecords` cards.

Every federal politician in the current Congress (including verified `0`-circuit officials) plus major 2024–2026 candidates and Louisiana state/parish officials is indexed so readers can verify both documented 1-hop, 2-hop, and 3-hop financial circuits and clean `0`-circuit controls.

## Evidentiary & Legal Boundary (`52 U.S.C. § 30119`)

Under `52 U.S.C. § 30119`, direct federal contractors are prohibited from making federal campaign contributions; employee-funded corporate PACs and separately incorporated non-federal-contracting subsidiaries operate under distinct FEC rules. Documented paths and `Δ`-day contract-to-contribution proximity establish verifiable structural circuits, not proof of an unlawful quid pro quo agreement.
