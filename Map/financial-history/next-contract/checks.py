"""Run python checks.py in the extracted folder. No downloads or third-party packages."""
from pathlib import Path
from datetime import date
from decimal import Decimal as D
from collections import Counter
import csv
root=Path(__file__).resolve().parent
def read(name):
    with (root/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def day(v):
    return date.fromisoformat(v)
def show(label, result):
    print(label, result)
awards=read('obligations.csv')
sub=read('subawards.csv')
trades=read('trades.csv')
days=read('daily-counts.csv')
assert len({v['record_id'] for v in trades}) == len(trades) == 65
assert len(awards)==4 and sum(D(r['obligatedAmount']) for r in awards)==D('1567740203.04')
show('Note 5. Contract obligations in USD', sum(D(r['obligatedAmount']) for r in awards))
show('Note 33. Days from award to P00003', (day(awards[-1]['signedDate'])-day(awards[0]['signedDate'])).days)
before=[v for v in sub if v['prime']=='Acquisition Logistics LLC']
assert len(before)==5
largest=max(before,key=lambda v:D(v['amount']))
show('Note 2. Largest prior subcontract', (largest['recipient_name'],largest['amount']))
assert largest['id']=='11859025'
# March price extremes in note 4 are quoted from regular trading in AMTM.
show('Note 4. Highest sale-day price less lowest purchase-day price in USD',D('26.13')-D('30.19'))
show('Notes 10-11. Louisiana FY1996 and FY1997 narrower grants in USD',6282717+7849531)
show('Note 11. Additional years before eligibility on a 20-year sentence',20*(85-75)/100)
show('Notes 12-13. Merger fee as a multiple of the civil fine',3000000//20000)
show('Note 19. Crants share of original shares, percent',100*750000/1000000)
show('Note 31. Contributions to Rebuilding America Now in USD',100000+125000)
assert all(sum(t['date']==row['date'] for t in trades)==int(row['matching_five']) for row in days)
show('Rows by issuer',dict(Counter(t['description'].split()[0] for t in trades)))
expected={'AMENTUM','GEO','CORECIVIC'}
for r in days:
    daytrades=[t for t in trades if t['date']==r['date'] and t['action']=='Purchase' and t['account']=='7']
    if expected.issubset({t['description'].split()[0] for t in daytrades}):
        show('Note 32. All three bought on '+r['date']+'. Indexed entries across all accounts that day',r['entries_in_index'])
