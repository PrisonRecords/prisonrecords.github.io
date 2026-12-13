"""Regenerate the source-linked issue reader after running the database builder.

Run python Map/database/issues/render.py from a checkout with the current database.
All inputs are public files. The reader works offline and sends no requests on load.
"""
from pathlib import Path
import argparse, csv, json, hashlib, sqlite3, io, zipfile, re, os
from urllib.parse import urlsplit
from collections import defaultdict, Counter
from contextlib import closing
HERE=Path(__file__).resolve().parent
BASE='https://prisonrecords.github.io/Map/database/issues/'
TOPICS={
 'crime':['Criminal cases','A formal criminal proceeding or admitted conduct under a non-prosecution agreement. Check the disposition and which party it covers.'],
 'conflict':['Conflicts of interest','An interest that may compete with an official duty. The card distinguishes a possible conflict from a ruling.'],
 'benefit':['Private benefit','Follow the possible incentive, payment or relief. An interest in a company does not establish personal receipt or motive.'],
 'coordination':['Coordination','Separate overlapping roles, reported contact, legitimate cooperation, alleged conduct and a proven conspiracy.'],
 'money':['Money flows','Trace the type of transaction and the last identifiable recipient. An authorization, balance and payment may describe different events.'],
 'reporting':['Disclosures and discrepancies','Compare omissions, changes, dates, reporting boundaries and reconciliations.'],
 'oversight':['Oversight','Who reviewed a decision, what the review covered and what action followed.'],
 'harm':['Harm in custody and beyond','Documented or alleged harm and the institutional response.'],
 'power':['Use of authority','Who could make a decision, exercise discretion or change a rule.']}
GROUPS={'trump_activity':'Trump disclosures and UAE','presidential_decisions':'Presidential decisions','louisiana_oversight':'Louisiana oversight',
 'money_trails':'Money trails','recurring_finance_claims':'Recurring finance','policy_finance_claims':'Policy and finance',
 'health_emergency_claims':'Health emergencies','enforcement_claims':'Enforcement','political_event_claims':'Political events',
 'oil_claims':'Oil and contracts','doj_claims':'Justice Department','election_claims':'Election disclosures',
 'covid_claims':'COVID finances','history_claims':'Historical investigations','financial_ledger':'Payment ledger',
 'evidence_questions':'Open records and reconciliations','map_relationships':'Linked map evidence','map_nodes':'Linked map subjects'}
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def hashed(x):return hashlib.sha256(x).hexdigest()
def table(rows):
 b=io.StringIO(newline='');wr=csv.DictWriter(b,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader()
 for r in rows:wr.writerow({k:compact(v)if isinstance(v,(dict,list))else v for k,v in r.items()})
 return b.getvalue().encode()
def compile_index(conn):
 conn.row_factory=sqlite3.Row
 def query(sql):return [dict(r) for r in conn.execute(sql)]
 def grouped(sql):
  result=defaultdict(list)
  for k,v in conn.execute(sql):result[k].append(v)
  return result
 original={r[0]:json.loads(r[1])for r in conn.execute("SELECT original_id,row_json FROM raw_rows WHERE dataset_id='issues'")}
 cards=query('SELECT a.* FROM issue_cards a JOIN items i ON i.item_id=a.item_id ORDER BY i.row_number')
 actors=grouped('SELECT issue_id,actor FROM issue_actors ORDER BY actor')
 tags=grouped('SELECT issue_id,topic FROM issue_topics ORDER BY topic')
 connections=grouped('SELECT issue_id,record_id FROM issue_links ORDER BY position')
 targets=set(x for values in connections.values() for x in values)
 records={}
 def reg(d):
  k=d['item_id'];ds,raw=k.split(':',1);d['dataset']=ds;d['id']=raw;records[k]=d
 for v in query("SELECT item_id,subject,claim_text,period,category,status,entity,person,qualification FROM claims"):
  reg(dict(item_id=v['item_id'],title=v['subject']or v['entity']or v['person'],fact=v['claim_text'],date=v['period'],label=v['category'],source_status=v['status'],who=' · '.join(dict.fromkeys(x for x in [v['entity'],v['person']]if x and x!=v['subject'])),limit=v['qualification']))
 for v in query('SELECT * FROM evidence_questions'):
  reg(dict(item_id=v['item_id'],title=v['title'],fact=v['observed'],date=v['last_review'],label=v['chapter'],source_status=v['evidence_status'],who=v['custodian'],limit=v['missing'],next_record=v['required_record']))
 for v in query('SELECT * FROM financial_entries'):
  reg(dict(item_id=v['item_id'],title=v['subject'],fact=' · '.join(x for x in [v['basis'],v['currency']+' '+v['amount_text'],v['detail']]if x),date=v['period'],label=v['state'],source_status=v['basis'],who=v['account'],limit='This row preserves the ledger’s accounting basis. Check the source before treating it as a cleared payment or adding it to other rows.'))
 for v in query('SELECT r.*,n.name fr,m.name dest FROM relationships r JOIN nodes n ON n.node_id=r.from_id JOIN nodes m ON m.node_id=r.to_id'):
  if v['item_id'] in targets:reg(dict(item_id=v['item_id'],title=v['label'],fact=v['notes']or v['label'],date=v['start_text'],label=v['relationship_type'],source_status='Map relationship',who=v['fr']+' → '+v['dest'],limit='Read the cited record for the scope of this relationship.'))
 for v in query('SELECT * FROM nodes'):
  if v['item_id'] in targets:reg(dict(item_id=v['item_id'],title=v['name'],fact=v['notes']or v['caption'],date='',label=v['kind'],source_status='Map subject',who='',limit=''))
 assert targets<=records.keys()
 refs=defaultdict(list);sourcepool=[];order={}
 for r in conn.execute("""SELECT c.item_id,c.ordinal,c.exact_url,c.title,c.locator,c.source_role,c.source_alias
 FROM citations c JOIN items i USING(item_id) WHERE i.item_kind IN ('claims','questions','issues','financial')
 OR EXISTS(SELECT 1 FROM issue_links e WHERE e.record_id=c.item_id) ORDER BY c.item_id,c.ordinal"""):
  k,n,u,t,loc,role,alias=r
  if not u.startswith(('https://','http://')):continue
  # Older registers sometimes repeat the lead citation title on later links.
  # Display a host and locator for secondary links, never an unrelated lead title.
  if role=='additional':t=''
  key=(u,t,loc)
  if key not in order:
   order[key]=len(sourcepool);sourcepool.append(dict(url=u,title=t,locator=loc))
  refs[k].append(order[key])
 for k,v in records.items():
  v['sources']=refs[k]
  if not v['sources']:raise ValueError('Source missing for '+k)
 for v in cards:
  key=v['issue_id'];orig=original[key]
  v['follow_up']=orig.get('follow_up')=='1'
  v['schedule']=json.loads(orig.get('schedule','{}'))
  if v['schedule']:
   assert all(x[-1] in [q["url"] for q in json.loads(orig['extra_sources'])] for x in v['schedule']['rows'])
  v['topics']=tags[key];v['actors']=actors[key];v['refs']=connections[key];v['sources']=refs[v['item_id']]
  assert sorted(json.loads(orig['topics']))==sorted(v['topics']) and set(tags[key])<=TOPICS.keys()
  assert v['refs']==json.loads(orig['record_ids'])
  assert v['refs'] or v['sources']
  v['url']=BASE+'#case='+key
 assert set(original)==set(r['issue_id']for r in cards)
 counts=Counter(v['dataset']for v in records.values())
 return dict(schema='1.1',base=BASE,topics=TOPICS,groups={k:GROUPS.get(k,k.replace('_',' '))for k in counts},
  coverage=dict(cards=len(cards),records=len(records),records_on_cards=len(targets),datasets=counts),
  cards=cards,records=list(records.values()),sources=sourcepool)
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--db',type=Path,default=HERE.parent/'prison-records.sqlite')
 ap.add_argument('--out',type=Path,default=HERE)
 args=ap.parse_args()
 with closing(sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True))as c:
  expected=c.execute("SELECT sha256 FROM datasets WHERE dataset_id='issues'").fetchone()
  if not expected or expected[0]!=hashed((HERE/'cards.csv').read_bytes()):raise SystemExit('Rebuild the database with the current cards.csv before rendering.')
  out=compile_index(c)
  steps=[dict(x) for x in c.execute('SELECT * FROM issue_schedule ORDER BY issue_id,position')]
  refs=list(c.execute('SELECT issue_id,record_id,original_id,position,ordinal,exact_url,locator,source_alias,capture_sha256,source_role FROM issue_evidence ORDER BY issue_id,position,ordinal'))
 data=compact(out);html=(HERE/'reader.template').read_text('utf8')
 assert html.count('/*PAYLOAD*/')==1
 html=html.replace('/*READER*/',(HERE/'reader.js').read_text('utf8')).replace('/*PAYLOAD*/',data.replace('<',r'\u003c').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029'))
 files={'index.html':html.encode(),'catalog.json':data.encode(),'schedules.csv':table(steps),'evidence.csv':table([dict(q)for q in refs]),
 'topics.csv':table([dict(issue_id=v['issue_id'],topic=k,label=TOPICS[k][0])for v in out['cards']for k in v['topics']]),
 'actors.csv':table([dict(issue_id=v['issue_id'],actor=a)for v in out['cards']for a in v['actors']])}
 included={**{k:(HERE/k).read_bytes() for k in ('tandem-actions.csv','catahoula-control.csv','series-xvi-sales.csv','award-counts.csv','prime-checks.csv')},**files,'cards.csv':(HERE/'cards.csv').read_bytes(),'README.md':(HERE/'README.md').read_bytes()}
 included['SHA256SUMS.txt']=''.join(hashed(b)+'  '+k+'\n'for k,b in sorted(included.items())).encode()
 z=io.BytesIO()
 with zipfile.ZipFile(z,'w')as f:
  for k,b in included.items():f.writestr(zipfile.ZipInfo(k,date_time=(2026,1,1,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
 if z.tell()>=150_000_000:raise ValueError('Split the export before publishing.')
 files['issues.zip']=z.getvalue()
 args.out.mkdir(parents=True,exist_ok=True)
 for k,b in files.items():
  p=args.out/k;tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(b);os.replace(tmp,p)
 print(compact(out['coverage']))
if __name__=='__main__':main()
