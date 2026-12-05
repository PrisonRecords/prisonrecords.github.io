# Data library
The CSVs are UTF-8, with headers and no workbook formulas. Monetary fields ending in cents use signed integer cents. USD fields retain reported dollar amounts; empty cells are unknown or not available, never zero by default. Public source identifiers resolve in [source catalog](../evidence/source_catalog.md); source export filenames, document fingerprints and original page or row numbers are preserved where available.

**Do not sum overlapping ledgers.** The selected LLC records are part of the broader state expenditure universe. Maintenance revenue and matched expense are two accounting views of related flows. Contracts, appropriations, forecasts and stock balances are not payments.

| Data table | Rows | Description |
|---|---:|---|
| [state_llc_postings.csv](state_llc_postings.csv) | 38264 | 38,264 signed state expenditure postings to selected LLC-labeled vendors; original public export filename, SHA-256 and row locator retained. Cents are integers. Not a loss estimate. |
| [repeated_posting_signatures.csv](repeated_posting_signatures.csv) | 30 | Identical full accounting fingerprints with invoice/date present; repeat-side sensitivity, not confirmed duplicate settlement. |
| [state_llc_payee_groups.csv](state_llc_payee_groups.csv) | 1207 | State posting groups by recorded business label, agency and geographic allocation. |
| [institutional_business_relationships.csv](institutional_business_relationships.csv) | 65 | Dated institutional contractor, operator and service relationships; evidence stage distinguished. |
| [state_llc_contract_rows.csv](state_llc_contract_rows.csv) | 30 | Selected public contract listing observations; award/contract values are not settled payments. |
| [state_llc_expense_categories.csv](state_llc_expense_categories.csv) | 517 | Signed selected LLC postings grouped by agency and accounting expense category. |
| [state_housing_parish_recipients.csv](state_housing_parish_recipients.csv) | 64 | Parish-named public-recipient groups in local adult-housing account; zero match is not proof of no payment. |
| [state_housing_category_totals.csv](state_housing_category_totals.csv) | 85 | All housing-account payee groups aggregated by scope and expense, excluding unnecessary individual payee labels. |
| [corporate_contribution_candidates.csv](corporate_contribution_candidates.csv) | 1691 | Exact normalized business-name candidates in public campaign contributions; raw filed observations, amendments not deduplicated. |
| [corporate_campaign_expense_candidates.csv](corporate_campaign_expense_candidates.csv) | 285 | Public campaign spending observations by candidate business name; not government vendor settlements. |
| [corporate_identity_register.csv](corporate_identity_register.csv) | 791 | Dated public corporate role/parent/member observations and unresolved legal-identity coverage; business roles only. |
| [sheriff_assurance_roster.csv](sheriff_assurance_roster.csv) | 64 | 64 sheriff offices, 63 FY2025 plus Orleans CY2024; audit-firm names and source locators. |
| [state_auditor_payment_name_matches.csv](state_auditor_payment_name_matches.csv) | 0 | Header-only zero-match output from the bounded state expenditure business-name screen. |
| [sheriff_reported_cost_rows.csv](sheriff_reported_cost_rows.csv) | 19 | Selected verified public professional/admin cost categories, not named-provider invoice amounts. |
| [reported_fund_routes.csv](reported_fund_routes.csv) | 110 | Annual fund-route observations with transfer type, source locator, accounting status and scope. |
| [lasalle_district_annual_funds.csv](lasalle_district_annual_funds.csv) | 16 | 16 annual LaSalle Economic Development District fund identities; matched ICE and GEO accounting flows not additive. |
| [lasalle_district_contract_notes.csv](lasalle_district_contract_notes.csv) | 17 | Dated audited notes describing institutional contract and fee relationships. |
| [evangeline_custodial_funds.csv](evangeline_custodial_funds.csv) | 3 | Three annual custodial additions/deductions and receivable/payable stocks. |
| [lasalle_district_balance_reconciliation.csv](lasalle_district_balance_reconciliation.csv) | 8 | Audited cash, receivables, payables and fund balance bridge; stocks not transaction amounts. |
| [institutional_accounting_observations.csv](institutional_accounting_observations.csv) | 33 | Selected maintenance, sponsorship, personnel, service expenditure and balance records; preserve evidence stage. |
| [twp_2015_provider_cohort.csv](twp_2015_provider_cohort.csv) | 2 | 2015 Legislative Auditor revenue components by private/sheriff provider group; December counts are not annual participant-days. |
| [catahoula_trust_account_report_index.csv](catahoula_trust_account_report_index.csv) | 4 | Four years of narrow agreed-upon procedures, not comprehensive assurance of all financial transactions. |
| [union_monthly_costs.csv](union_monthly_costs.csv) | 727 | 727 institutional account-month observations, January 2024–October 2026; published month/YTD values and source page locators. |
| [union_welfare_fund.csv](union_welfare_fund.csv) | 3 | Three annual audited welfare-fund reconciliations, signed expense/transfer treatment. |
| [union_fy2025_reconciliation.csv](union_fy2025_reconciliation.csv) | 8 | Presentation bridge from December internal net to audited net; adjustments not verified journal entries. |
| [union_fy2024_reconciliation.csv](union_fy2024_reconciliation.csv) | 5 | Audited/internal FY2024 presentation reconciliation. |
| [union_2026_fee_ledger.csv](union_2026_fee_ledger.csv) | 10 | Monthly professional-fee and work-release revenue categories; no named payee settlement. |
| [union_control_findings.csv](union_control_findings.csv) | 14 | Public audit/AUP control observations and limits; unidentified contracted CPA not attributed to a named firm. |
| [union_financial_events.csv](union_financial_events.csv) | 17 | Dated fund movements, authorizations and named institutional relationships. |
| [union_historical_welfare_findings.csv](union_historical_welfare_findings.csv) | 14 | Historical audit exceptions and quantified findings distinguished from current balances. |
| [union_historical_welfare_balances.csv](union_historical_welfare_balances.csv) | 5 | Historical reported welfare balances, not presumed losses. |
| [union_comparable_cost_windows.csv](union_comparable_cost_windows.csv) | 20 | Matched-period YTD cost comparisons; timing and service scope matter. |
| [union_ytd_bridges.csv](union_ytd_bridges.csv) | 105 | Year-to-date versus reported-month sum residuals, preserving source locator. |
| [caddo_corporate_filing_rows.csv](caddo_corporate_filing_rows.csv) | 6 | Six observations verified on original public filings; not necessarily distinct cleared payments. |
| [jackson_e911_financial_series.csv](jackson_e911_financial_series.csv) | 5 | Published fund-basis and government-wide measures are distinct. Source page 12 (2024 page 15). |
| [catahoula_fiscal_comparison.csv](catahoula_fiscal_comparison.csv) | 8 | Audited fund versus government-wide measures; the two FY2025 closing presentations remain unresolved. |
| [catahoula_aup_comparison.csv](catahoula_aup_comparison.csv) | 4 | Selected tests only; FY2022–24 reports signed together in December 2024. |
| [interstate_contract_actions.csv](interstate_contract_actions.csv) | 5 | Official county procurement actions. Do not sum superseding amendments or infer payments. |
| [national_and_historical_measures.csv](national_and_historical_measures.csv) | 16 | Comparative measures with units, accounting stage and distinct scope. |

## Reading the columns
- source_ids: semicolon-separated identifiers in the public source catalog. Source identifiers contained in JSON locators have the same role.
- source_file / source_sha256 / row_in_file: source export label, original fingerprint and row locator, or a public source identifier where a PDF has been packaged.
- pdf_page and related page fields: original document page numbers, not excerpt page numbers.
- status / stage / scope / qualification: evidence category, coverage or limitation. Preserve these when aggregating.
- net_cents: signed sum; positive_cents and negative_cents show the two components where available.
- name_key: normalized recorded business label, not a verified unique company identifier.

A header-only match table represents a completed zero-match screen in its stated universe, not proof of absence elsewhere. A full column list and row counts are in [data_catalog.json](../evidence/data_catalog.json).


## Additional tables and structured context

- [accounting_engagements.csv](accounting_engagements.csv): Dated public administrative and assurance engagements, not actual fee settlements.
- [state_local_housing_payee_groups.csv](state_local_housing_payee_groups.csv): Adult local housing account aggregates; includes LLC subset.
- [union_cost_windows.csv](union_cost_windows.csv): Reported YTD bridges and discrepancies from monthly sums.
- [financial_scope.json](financial_scope.json): Financial perimeter, scope totals, source windows, agency totals and overlap caveats.
- [corporate_identity_evidence.json](corporate_identity_evidence.json): Dated corporate ownership or business-role evidence; source links and limitations.

Additional tables overlap the primary accounting and state ledger data; they must not be summed with them. The original-document SHA-256 and original page locators refer to the full publisher document, not necessarily the included excerpt. The source cross-reference resolves the additional identifiers.


## Additional business, governance and employer-relief tables

- [broussard_reported_campaign_rows.csv](broussard_reported_campaign_rows.csv): Selected raw political expenditure observations, public business labels and filed purposes; overlapping filing versions are not unique settlements. (545 rows)
- [broussard_reported_payer_groups.csv](broussard_reported_payer_groups.csv): Grouped views of selected campaign expenditure rows; not independent additional amounts. (26 rows)
- [bl_landry_reported_filing_rows.csv](bl_landry_reported_filing_rows.csv): Selected exact and abbreviated accounting-name political filing observations; original public report ID and row reference; no private path. (201 rows)
- [bl_landry_original_report_matches.csv](bl_landry_original_report_matches.csv): Selected original-report observations with page references and retained source fingerprints. (11 rows)
- [bl_landry_transition_rows.csv](bl_landry_transition_rows.csv): Transition accounting rows; overlaps broader transition register, not additional unique receipts. (21 rows)
- [staffing_accounting_transition_rows.csv](staffing_accounting_transition_rows.csv): Selected gubernatorial transition/inauguration expenditure observations with report pages and purposes; preserve duplicate-file observations. (32 rows)
- [bl_landry_federal_filing_rows.csv](bl_landry_federal_filing_rows.csv): Federal reported expenses; reconcile state and federal channels before counting unique disbursements. (12 rows)
- [assumption_control_history.csv](assumption_control_history.csv): Annual audit control observations; original report URL, fingerprint and page references, no local path. (13 rows)
- [selected_ppp_loans.csv](selected_ppp_loans.csv): Eleven selected exact borrower-level PPP records, six SBA forgiveness observations and five separately revalidated USAspending loan values. Amount types remain separate. (11 rows)
- [selected_business_evidence.csv](selected_business_evidence.csv): Ten separate business dossiers, operational evidence, and loan observations; unresolved legal and financial identity distinctions retained. (10 rows)
- [montana_investment_chronology.csv](montana_investment_chronology.csv): Retained public registry and financial disclosure chronology; no private addresses, operational security details or customer information. (5 rows)
