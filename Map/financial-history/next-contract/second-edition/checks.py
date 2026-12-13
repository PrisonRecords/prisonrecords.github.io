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
show('Note 64. Contract obligations in USD', sum(D(r['obligatedAmount']) for r in awards))
show('Note 64. Days from award to P00003', (day(awards[-1]['signedDate'])-day(awards[0]['signedDate'])).days)
before=[v for v in sub if v['prime']=='Acquisition Logistics LLC']
assert len(before)==5
largest=max(before,key=lambda v:D(v['amount']))
show('Note 51. Largest prior subcontract', (largest['recipient_name'],largest['amount']))
assert largest['id']=='11859025'
# March price extremes in note 56 are quoted from regular trading in AMTM.
show('Note 56. Highest sale-day price less lowest purchase-day price in USD',D('26.13')-D('30.19'))
show('Note 36. Louisiana FY1996 and FY1997 narrower grants in USD',6282717+7849531)
show('Note 1. Additional years before eligibility on a 20-year sentence',20*(85-75)/100)
show('Notes 6-7. Merger fee as a multiple of the civil fine',3000000//20000)
show('Note 25. Crants share of original shares, percent',100*750000/1000000)
show('Note 40. Contributions to Rebuilding America Now in USD',100000+125000)
assert all(sum(t['date']==row['date'] for t in trades)==int(row['matching_five']) for row in days)
show('Rows by issuer',dict(Counter(t['description'].split()[0] for t in trades)))
expected={'AMENTUM','GEO','CORECIVIC'}
for r in days:
    daytrades=[t for t in trades if t['date']==r['date'] and t['action']=='Purchase' and t['account']=='7']
    if expected.issubset({t['description'].split()[0] for t in daytrades}):
        show('Note 50. All three bought on '+r['date']+'. Indexed entries across all accounts that day',r['entries_in_index'])

# Tables in the inspector general reports, in billions of dollars.
audit=read('audit-ledger.csv')
def total(rows,k):
    return sum(D(r[k] or '0') for r in rows)
old=[r for r in audit if r['fiscal_year']=='1999']
for r in audit:
    for unit in ('bn','entries'):
        assert sum(D(r[x+'_'+unit] or '0') for x in ('supported','unsupported_or_invalid','improper','not_reviewed'))==D(r['total_'+unit])
assert total(old,'total_bn')==D('7584.8') and total(old,'total_entries')==16549
assert total(old,'unsupported_or_invalid_bn')==D('2305.8')
assert total(old,'unsupported_or_invalid_entries')==10161
for name in ('Army','Navy','Air Force','Other Defense'):
    group=[r for r in old if r['scope'].startswith(name)]
    show('Note 15. '+name+' questioned, billions USD',total(group,'unsupported_or_invalid_bn'))
feb,may,sept=[r for r in audit if r['fiscal_year']=='2000']
assert all(may[k]==sept[k] for k in may if k not in ('report_date','source','pdf_page'))
for k in ('supported_bn','unsupported_or_invalid_bn','total_bn'):
    show('Note 19. February to May change, '+k,D(may[k])-D(feb[k]))
assert D(sept['total_bn'])-D(may['total_bn'])==0
show('Note 29. SAIC, two obligations combined in USD',82350557+24811853)
sales=read('proceeds.csv')
gross=total([r for r in sales if r['kind']=='gross sale'],'usd_millions')
assert gross==D('2205.8')
show('Note 58. Gross sale prices added, millions USD',gross)
show('Note 59. Identified uses including buyback, approximate millions USD',total([r for r in sales if r['kind']=='use of proceeds'],'usd_millions'))
# No inference about the identity of the dealer, who sold into the buyback,
# whether the same lots were sold, or positions on later dates.
cxw={r['date']:r for r in trades if r['description']=='CORECIVIC INC'}
lo=D(cxw['2026-04-13']['low_usd'])/D('19.96')
hi=D(cxw['2026-05-15']['high_usd'])/D('20.50')
assert lo>hi
show('Note 60. Two-row regular-session share comparison, before fees',(round(lo,2),round(hi,2)))
services=total(read('california-services.csv'),'obligation_usd')
assert services==D('39812137.31')
show('Note 65. Separate post-sale CA service order, USD',services)
