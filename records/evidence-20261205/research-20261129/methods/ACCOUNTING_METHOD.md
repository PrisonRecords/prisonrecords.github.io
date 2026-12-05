# Accounting and verification methods

## Selected state expenditure scope

The retained state expenditure universe consists of 389,406 DPSC posting rows from seven source files covering FY2020–26 (partial). The selected ledger uses fourteen recorded agency accounts and explicitly LLC/PLLC-labeled vendors. Nine institutional accounts and five other correctional-related accounts are treated separately. The selection uses recorded vendor-name syntax, including LLC and limited liability company variants; it is not an authoritative registry count. Original filename, original SHA-256 and original row number identify each selected source posting. The included CSV adds category, expense type, invoice, funding and fiscal-year fields joined on those exact source locators. Monetary calculations use signed integer cents.

The local adult-housing account is broader than the LLC selection. Its parish-recipient groups are selected by explicitly parish-named public recipient labels. Other or unallocated labels are represented by grouped expense scope, not assumed missing or diverted. The residual is the difference between the entire housing account and the named parish groups. Data rows preserve original recorded labels; repeated labels, aliases, mergers and legal changes require independent resolution.

## Repeated accounting fingerprints

Group the selected postings with non-null invoice identifier and posting date by department, agency, category, expense type, recorded vendor, normalized vendor, funding type/description, capital project, grant match, invoice, posting date, fiscal year, amount in cents and source tags. Keep groups with more than one identical signature. The repeat-side sensitivity equals the signed cents times multiplicity minus one, summed over these groups. This yields 30 groups and $162,663.04. Source row locators and multiplicity are in repeated_posting_signatures.csv. Identical signatures can reflect duplicate export entries, distinct accounting distributions or actual duplicate payments. The calculation does not adjudicate which explanation applies.

## Distinct accounting bases

Maintain separate stages for approved contract prices, budget estimates, invoices, signed postings, interfund transfers, receivables/payables and settlements. A fund transfer may be a journal entry in a master account. Audited financial statements may present the same activity on a governmental-fund or government-wide basis; accrual, capital, pension and debt adjustments reconcile these presentations. Do not aggregate across incompatible periods, bases or source and destination views of one transaction.

Monthly Union comparisons use published year-to-date endpoints so that revisions and omitted month values remain visible. Published month values and YTD-minus-month-sum residuals are retained in the data. Selected costs do not identify the ultimate vendor.

## Disclosure and assurance scope

Corporate campaign name candidates are raw filed observations. They are not bank settlements or a determination of affiliation or causation. The public auditor roster identifies firm labels on reports rather than a full historic population of engagements. The header-only state payment candidate table denotes the completed exact-name screen in its stated state universe; local/private payment data remain outside its scope.

## Record integrity

Each included selected-page PDF is linked by the source catalog to its public publisher or identifying record and the original page number mapping. The original fingerprint, when available, identifies the full source file; the excerpt fingerprint identifies the included selected-page PDF. Selected-page copies omit unrelated pages and document-level working metadata; consult the public originals for full context. The manifest lists all payload files and their SHA-256 fingerprints. The verification script runs without network access or third-party packages. It checks payload integrity and key accounting identities. It cannot independently establish the legal or economic meaning of a recorded transaction.
