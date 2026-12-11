"""Run python verify.py in this folder. Rechecks local records with the standard library.
Values are US cents unless a column specifies thousands of dollars. Statements are as of the snapshot.
This checks internal arithmetic, joins and duplication, without fetching external files."""
import csv
from pathlib import Path
from decimal import Decimal as D,ROUND_HALF_UP
from collections import Counter
base=Path(__file__).resolve().parent
def rows(f):
 with (base/f).open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def check(title,found,want):
 if found!=want:raise ValueError((title,found,want))
 print('PASS',title,'=',found)
def total(rr,f='usd_cents'):return sum(int(x[f]) for x in rr)
def ratio(x,y):return (D(100)*x/D(y)).quantize(D('0.01'),rounding=ROUND_HALF_UP)
v=rows('vendor.csv');f=rows('fund.csv');o=rows('orders.csv')
check('V03 gross lines and cents',(len(v),total(v)),(38,13311404823))
r=[x for x in v if x['status']=='returned']
check('V03 returns',(len(r),total(r)),(3,269558789))
check('V03 unflagged debits',total(v)-total(r),13041846034)
check('V03 repeated names',sorted({x['payee'] for x in r}&{x['payee'] for x in v if x not in r}),['Argus Media','Veridos'])
for group,n,t in [('Cash distribution',6,529023595),('Advisory and limited assurance',2,1833070700),('Legal services',2,500000000)]:
 sub=[x for x in v if x['subset']==group]
 check(group,(len(sub),total(sub)),(n,t))
check('V01 total and active balances',1226371530836+1251536544-1210762219955,16860847425)
check('V01 active',16860847425-5000000,16855847425)
check('V02 distributed USD',sum([99418800,80175600,79341600,64235900,33732900]),356904800)
check('V02 pending USD',549760000-356904800,192855200)
FY=[x for x in f if x['fiscal_table']=='2026'];cargo=[x for x in f if x['cargo']=='1']
check('F01 four DDC dockets',(len(set(x['ddc'] for x in cargo)),total(cargo)),(4,12347114195))
check('F02 FY2026 with Other',(len(FY),total(FY)),(13,24760275701))
check('F01 and F02 overlap',[x['ddc'] for x in cargo if x in FY],['25-cv-897'])
top=sorted(FY,key=lambda x:-int(x['usd_cents']))[:2]
check('F02 two largest, share %',(total(top),ratio(total(top),total(FY))),(24161508223,D('97.58')))
check('F02 Adani',27500000000*3//4,int(top[0]['usd_cents']))
check('F02 Bella diagnostic only',round(D('0.75')*2668139767)-next(int(x['usd_cents']) for x in f if x['ddc']=='20-cv-1791'),907797)
subset=[x for x in o if x['import_fuel']=='1']
check('B01 task numbers',[int(i['task_order']) for i in subset],[5,7,8,9,10])
for key,s,t in [('questioned_usd_000',176414,221418),('award_fee_paid_usd_000',43480,56515)]:
 check(key+' fuel orders in thousands',total(subset,key),s)
 check(key+' display rounding difference, thousands',abs(total(o,key)-t),1)
 print('Published table denominator',t,'fuel share %',ratio(s,t))
check('A04 carrier concentration rounded to tenths',round(100*1619000000/4636891322,1),34.9)
check('A05 retail difference USD',4581794675-4091364040,490430635)
check('A05 WTCP scoped net USD',4091364040-10352540-31030471-5898714,4044082315)
check('A06 issued USD',1265220000+235595000,1500815000)
check('B06 promised cents',5023950+15026535,20050485)
check('B07 remaining due USD',13677621-1677621,12000000)
check('B11 combined ceiling USD',304000000+145000000,449000000)
check('B13 reports unavailable in review',126-23,103)
check('H02 approximate acreage',245000-110000,135000)
check('H03 reported 1973 share %',ratio(13000,1000000),D('1.30'))
check('H04 approximate residual USD',30300000-12200000-2100000,16000000)
check('U01 subset %',ratio(161,5121),D('3.14'))
inc=rows('iraq_income.csv')
check('B17 four reporting years, USD millions',(total(inc,'revenue_usd_millions'),total(inc,'operating_income_usd_millions')),(20800,501))
check('V04 custody debit minus base and exercised, cents',1817570700-1793360234,24210466)
check('Spanish record count',len(rows('resumenes.csv')),48)
cases=rows('summaries.csv');refs=rows('sources.csv');links=rows('source_links.csv');idx=rows('crosswalk.csv')
ids={c['id'] for c in cases}
check('new unique IDs',len(ids),48)
check('all summary bodies below 2000 characters',all(0<len(c['title']+'\n\n'+c['text'])<=1999 for c in cases),True)
check('legacy screens',Counter(c['series'] for c in idx),Counter({'EVT':106,'W':65}))
check('unique legacy titles by key',len(set(x['key'] for x in idx)),171)
check('entries with sources',{x['id'] for x in links}==ids,True)
check('valid joins',{x['source'] for x in links}=={x['source'] for x in refs},True)
check('unique pairs',len(set((x['source'],x['id']) for x in links)),len(links))
check('locator set',all(x['url'].startswith('https://') for x in refs),True)
check('group links',all(set(x['ids'].split())<=ids for x in rows('comparisons.csv')),True)
check('review queue',set(c['id'] for c in cases if c['action'] in ['PURSUE','MONITOR'])=={x['id'] for x in rows('queue.csv')},True)
print(len(links),'citations across',len(refs),'source identifiers')

expected_war = {'W62':'L03','W63':'L03','W64':'F03','W65':'L04'}
for k, target in expected_war.items():
    record = next(x for x in idx if x['key'] == k)
    check(k+' comparison', record['linked'], target)
    for table in ('summaries.csv','claims.csv'):
        line = next(x for x in rows(table) if x['id']==target)
        check(k+' reverse link in '+table, line['related'].split().count(k), 1)

with open('kpmg-order-20261211.json', encoding='utf8') as source:
    import json
    order = json.load(source)
actions = order['queries']['trans']['rows']
check('V04 original federal obligation', actions[0]['federal_action_obligation'], 5000000)
check('V04 five actions total', (len(actions),sum(x['federal_action_obligation'] for x in actions)), (5,14943857))
check('V04 original debit and obligation difference', 18175707-actions[0]['federal_action_obligation'], 13175707)
check('V04 attributed federal account', order['queries']['accounts']['rows'][0]['federal_account'], '072-1037')
check('V04 two funding rows leave gross outlay blank', [x['gross_outlay_amount'] for x in order['queries']['funding']['rows']], [None,None])
