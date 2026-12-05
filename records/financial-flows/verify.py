"""Validate public figures and exhibits; build the downloadable evidence pack."""
from pathlib import Path
from decimal import Decimal
import csv, hashlib, json, zipfile
root=Path(__file__).resolve().parent
def load(name):return json.loads((root/name).read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
f=load('figures.json'); t=f['fiduciary24']; assert t['opening']+t['additions']-t['deductions']==t['ending']==t['cash']+t['due_from_sheriff']
for year,row in f['fy'].items(): assert row['government']+row['phone_commissary']==row['identified_revenue']
assert sum(f['ice']['camp57_budget_2025_12_03'].values())==f['routes']['camp57']['authority']
assert sum(i['pct'] for i in f['routes']['ownership']['members'])==100
assert 10941638+54044729==f['routes']['winn']['maintenance_expenses']
with (root/'payment-documents.csv').open(encoding='utf-8-sig') as h: rows=list(csv.DictReader(h))
for year,val in f['state_housing'].items():
 posted=sum(Decimal(r['amount_usd'].replace(',','')) for r in rows if r['fy']==year and r['agency']=='LOC HOUSING ST ADULT OFFENDERS'); assert posted==Decimal(str(val)),(year,posted,val)
b=load('bridge-data.json'); c=b['catahoula']
for y in ('2023','2024'):
    assert Decimal(str(c[y]['state_postings']))==Decimal(str(f['state_housing'][y]))
    assert c[y]['intergovernmental']==f['fy'][y]['government']
    assert Decimal(str(c[y]['difference']))==Decimal(c[y]['intergovernmental'])-Decimal(str(c[y]['state_postings']))
for k in ('state_postings','intergovernmental','difference'):
    assert Decimal(str(c['change'][k]))==Decimal(str(c['2024'][k]))-Decimal(str(c['2023'][k]))
w=b['winn']; a=w['prison_maintenance_added_revenue']
assert w['budget_revenue']+a==w['statement_revenue']
assert w['budget_expenditure']+a==w['statement_expenditure']
assert w['personnel_and_benefits']+w['operating_services']==a
assert w['budget_revenue']-w['budget_expenditure']==w['statement_revenue']-w['statement_expenditure']==w['net_before_and_after']
files=[p for p in sorted(root.rglob('*')) if p.is_file() and p.name not in ('evidence.zip','checksums.sha256') and '__pycache__' not in p.parts]
(root/'checksums.sha256').write_text(''.join(sha(p)+'  '+p.relative_to(root).as_posix()+'\n' for p in files),'utf8')
with zipfile.ZipFile(root/'evidence.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files+[root/'checksums.sha256']: z.write(p,p.relative_to(root).as_posix())
with zipfile.ZipFile(root/'evidence.zip') as z: assert not z.testzip()
print('Validated',len(rows),'agency rows;',len(files),'files;',sha(root/'evidence.zip'))
