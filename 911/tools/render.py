"""Check and render the 9/11 packet.

Run from the repo root:  python3 911/tools/render.py
- Fails if a claim cites a source id missing from sources.csv.
- Writes 911/CLAIMS.md and 911/SOURCES.md from the two CSV files.
Edit the CSV files, never the generated .md files.
"""
import csv, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADES = ['holds', 'partly', 'unresolved', 'does not hold']

def rows(name):
    with open(os.path.join(HERE, name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def ids(cell):
    return [x.strip() for x in cell.split(';') if x.strip()]

def cell(t):
    return t.replace('|', '\\|').replace('\n', ' ')

sources = rows('sources.csv')
claims = rows('claims.csv')
known = {s['id'] for s in sources}
errors = []
for c in claims:
    if c['grade'] not in GRADES:
        errors.append(f"{c['id']}: unknown grade {c['grade']!r}")
    for sid in ids(c['sources_for']) + ids(c['sources_against']):
        if sid not in known:
            errors.append(f"{c['id']}: cites unknown source {sid}")
if errors:
    sys.exit('\n'.join(errors))

cited = Counter(s for c in claims for s in ids(c['sources_for']) + ids(c['sources_against']))
n = Counter(c['grade'] for c in claims)

out = ['# 9/11 claims ledger', '',
       'Generated from `claims.csv` by `tools/render.py`. Edit the CSV, then rerun.', '',
       f"{len(claims)} claims: " + ', '.join(f"{n[g]} {g}" for g in GRADES) + '.', '',
       'Grades: **holds** means primary records support it; **partly** means the core fact is real but the claim goes further than the record; '
       '**unresolved** means credible evidence exists on both sides and the deciding test has not been done; '
       '**does not hold** means the records contradict it or nothing supports it.', '']
groups = [('D', "Daniel's thesis"), ('L', 'Loose Change'), ('A', 'AE911Truth'), ('K', 'Saudi support and other leads')]
for prefix, title in groups:
    out += [f'## {title}', '']
    for c in [c for c in claims if c['id'].split('-')[1].startswith(prefix)]:
        out += [f"### {c['id']}: {c['claim']}", '',
                f"**Grade: {c['grade']}.** {c['finding']}", '',
                f"- **Raised by:** {c['raised_by']}",
                f"- **For:** {c['evidence_for'] or 'nothing in the record'} {('(' + ', '.join(ids(c['sources_for'])) + ')') if c['sources_for'] else ''}",
                f"- **Against:** {c['evidence_against'] or 'nothing in the record'} {('(' + ', '.join(ids(c['sources_against'])) + ')') if c['sources_against'] else ''}",
                f"- **What would settle it:** {c['what_would_settle']}",
                f"- **Manuscript part:** {c['manuscript_part']}", '']
open(os.path.join(HERE, 'CLAIMS.md'), 'w', encoding='utf-8').write('\n'.join(out))

out = ['# 9/11 sources index', '', 'Generated from `sources.csv` by `tools/render.py`. Edit the CSV, then rerun.', '',
       '| ID | Source | Date | What it shows | Checked | Funding or interest | Cited by claims |', '|---|---|---|---|---|---|---:|']
for s in sources:
    out.append(f"| {s['id']} | [{cell(s['title'])}]({s['url']}), {cell(s['issuer_or_author'])}. {cell(s['locator'])} | {s['date']} | {cell(s['what_it_shows'])} | {cell(s['checked'])} | {cell(s['funding_or_interest'])} | {cited.get(s['id'], 0)} |")
open(os.path.join(HERE, 'SOURCES.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(f"OK: {len(claims)} claims, {len(sources)} sources, grades {dict(n)}")
