# How the money moved · Cómo se movió el dinero

[Venezuela’s 15 sectors and 38 vendor debits](https://prisonrecords.github.io/Map/financial-history/presidential-decisions/#venezuela)

[English reader](https://prisonrecords.github.io/Map/money-trails/index.html) · [Edición en español](https://prisonrecords.github.io/Map/money-trails/es.html) · [Download both editions and verification files](https://prisonrecords.github.io/Map/money-trails/evidence.zip)

**10 December 2026.** Start with the four documented cases in [English](Summaries.md) or [Spanish](Resumenes.md). Follow each one to the comparison and the missing record. Use the source links below each of the 48 summaries to check the findings.

## What to count

Each of the 12 comparisons names its own unit. An employee, an order and a court case can overlap. The 106 political cases and 65 war companion titles in crosswalk.csv form an index. Links identify useful comparisons, without labeling every event as misconduct. The two language editions describe the same underlying records.

## Verify

Run python verify.py from the extracted folder with Python 3.10 or newer. The standard library is sufficient. Compare the output to replay.txt. The checks cover amounts, duplicated entries, limits on summary length and source joins. They do not verify personal liability or the authenticity of bank records.

- summaries.csv and resumenes.csv contain the texts. Match id to source_links.csv and then source to sources.csv. The English claims.csv supplies one row per summary to the public SQLite dataset money_trails. Each row can cover multiple measures, so no single amount field is assigned.
- four-cases.csv connects findings to open comparisons. comparisons.csv and comparaciones.csv record the comparison units. queue.csv lists 39 public questions and document checks. Dates are requested response dates. No response is presumed.
- fund.csv uses US cents. One Janaf deposit is part of both views. Prior means the Fund’s combined earlier-year table. vendor.csv uses US cents. A returned debit remains in the gross ledger. An unflagged entry still needs a receiving record.
- orders.csv reproduces GAO-07-839 tables 1 and 3 in thousands of dollars. Order 4 combines two lines, 86 and 39. Published totals differ from the rounded row sums by one unit per column. iraq_income.csv uses millions of dollars. Comparative 2003 data come from the 2004 filing.
- CONFIRMED describes a documented event. OBFUSCATED describes aggregation or missing record links. VEILED describes a private reporting boundary. OPEN_LEAD describes an unresolved question. None of these labels determines intent. COMPLETE, HOLD, PURSUE and MONITOR describe the state of a specific question at this review date.

The package includes tables and source links. Linked originals remain with their publishers. SHA256SUMS.txt lists the package contents apart from itself and the containing ZIP.

Los archivos contienen resúmenes, tablas y referencias. Cada comparación indica qué se cuenta. Los importes de fund.csv y vendor.csv están en centavos de dólar. Los de orders.csv están en miles de dólares y los de iraq_income.csv en millones. El archivo verify.py verifica la aritmética y los vínculos internos sin descargar los originales.
