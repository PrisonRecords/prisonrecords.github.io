'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels=Object.fromEntries(Object.entries(data.topics).map(([k,v])=>[k,v[0]]));
labels.conspiracy='Conspiracy';
const cards=data.cards,rows=data.records,sources=data.sources,by=new Map(cards.map(x=>[x.issue_id,x])),original=new Map(rows.map(r=>[r.item_id,r])),links=new Map();
const fmt=x=>x.toLocaleString('en-US'),uniq=x=>[...new Set(x)],nc=cards.length;
const neutral={None:'No case assessed'},alias={crime:'criminal crimes criminality',conflict:'conflict of interest conflicts recusal',coordination:'coordination coordinated',benefit:'self-serving self-interest private benefit beneficiaries personal gain',harm:'injury abuse harm',power:'discretion authority',reporting:'reporting discrepancies disclosures',oversight:'oversight accountability',money:'money accounts payments'};
const isCase=x=>!!x.issue_id,uid=x=>x.issue_id||x.item_id,conspiracy=x=>/^Conspiracy |^Civil verdict vacated$/.test(x.coordination);
const topics=x=>[...x.topics,...(conspiracy(x)?['conspiracy']:[])];
const norm=t=>String(t||'').normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f]/g,'').replace(/(\d),(?=\d)/g,'$1').replace(/[’'"]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const clip=(v,n=108)=>v.length>n?v.slice(0,n).replace(/\s+\S*$/,'')+'…':v;
function sourceIDs(x){return isCase(x)?uniq([...x.sources,...x.refs.flatMap(id=>original.get(id).sources)]):x.sources}
function recordsOf(x){return x.refs.map(id=>original.get(id))}
for(const x of cards)for(const rid of x.refs){if(!links.has(rid))links.set(rid,[]);links.get(rid).push(x.issue_id)}
function standard(s){return s&&s!=='None'?s:''}
function posture(x){return isCase(x)?(x.outcome==='Not assessed'?standard(x.legal_status)||x.basis:x.outcome):x.source_status}
const content=new Map(),years=new Map();
for(const r of rows){
 content.set(r.item_id,norm([r.item_id,r.title,r.who,r.fact,r.date,r.limit,r.next_record,r.label,r.source_status,data.groups[r.dataset],...r.sources.map(i=>sources[i].locator)].join(' ')));
 years.set(r.item_id,Number((r.date.match(/(?:18|19|20)\d{2}/)||[])[0])||0)
}
for(const x of cards){
 content.set(x.issue_id,norm([x.issue_id,x.year,x.title,x.area,x.actors.join(' '),x.basis,standard(x.legal_status),standard(x.coordination),...((x.schedule?.rows||[]).flatMap(row=>row.slice(0,-1))),x.disposition,x.outcome,x.authority,x.effect,x.finding,x.stake,x.qualification,x.next_record, ...x.refs.map(k=>original.get(k).id),...x.topics.map(k=>alias[k]),conspiracy(x)?'conspiracy conspiratorial':'',x.issue_id.startsWith('union')?'inmate welfare commissary':'',x.area==='UAE and World Liberty'?'united arab emirates':''].join(' ')));
 years.set(x.issue_id,x.year)
}
function options(id,first,values){
 $(id).innerHTML='<option value="">'+esc(first)+'</option>'+values.map(v=>'<option value="'+esc(v[0])+'">'+esc(v[1])+'</option>').join('')
}
const pairs=v=>uniq(v).sort((a,b)=>a.localeCompare(b)).map(x=>[x,x]);
const stopped=x=>['Unconditional discharge','No discipline','Prosecution declined'].includes(x.outcome);
const awardIDs=new Set(["tandem-offers","tandem-exclusion","tandem-inquiry","logix-order","vulcan-request","vulcan-waiver","vulcan-before","dominari-price","dominari-exercises","dominari-buyback","xtend-adviser","xtend-records","xtend-split"]);
const priorityIDs=new Set([...awardIDs,"xvi-warrants","xvi-sales","xvi-continuity","tandem-linkage","powerus-supplier","umac-advisory","powerus-quarter","powerus-bonuses","av-funds","av-adviser","dominari-interests","placement-agents","tandem-orders","american-ventures","powerus-bridge","dominari-roles","powerus-revenue","nvidia-requests","nvidia-pay","nvidia-return","doj-succession","uae-directors","aryam-proceeds","usd1-interest","energy-holdings","portfolio-scale","iran-costs","iraq-kbr-fee","iraq-oil-holds","iraq-dfi-settlement","kirkuk-order","catahoula-housing","catahoula-control","catahoula-open","catahoula-balance","sheriff-donors","catahoula-funds","catahoula-plea","catahoula-indictment","union-welfare","union-bookkeeping","richwood-unused-beds","lasalle-family","tallulah-debt"]);
const groups={
 decisions:['Award decisions','Compare the Air Force offer counts, identify the buyer on a disputed purchase order and distinguish the Vulcan loan from the reported Commerce payment. The shareholder records track securities and fees separately.',x=>awardIDs.has(x.issue_id)],
 powerus:['Powerus and investors','Follow Defense commitments, supplier balances and the shareholder filings. Use Compare on a card to read both sides together. The fund sales predate the orders. Separate named stock awards from distributions to unnamed members.',x=>x.group_id==='powerus-ownership'],
 priorities:['Current priorities','Start with Tandem’s funded orders, the three American Ventures series and the SEC requests. Compare the Iraq judgment with the Iran estimates, then check the Louisiana recipients and custody cases. Each record states the next document needed.',x=>priorityIDs.has(x.issue_id)],
 follow:['Follow the money','What happened after the finding? These cards connect decisions to later balances, disbursements, claims and unresolved collections. Open any table row for the original source.',x=>x.follow_up],
 stopped:['Punishment withheld','An express decision against prosecution, a documented failure to discipline or a conviction without a sentence penalty. The cards identify other consequences.',stopped],
 response:['Institutional response','These cards trace what an institution did after a ruling or audit. A change in procedure, a takeover or a closed recommendation does not establish repayment or punishment.',x=>['Recommendation closed','Correction reported','Recommendations open','Contract action','No recommendations','Institutional remedy','State takeover','Repeat finding'].includes(x.outcome)],
 scrutiny:['Review or complaint','Includes requests, referrals, investigations and civil complaints. Two cards can concern the same proceeding. None of these steps establishes guilt.',x=>['Oversight requested','Review referred','Review initiated','Complaint filed'].includes(x.outcome)],
 sanctions:['Prison or financial penalty','A sentence or financial sanction was imposed. Read each card to distinguish an order from actual payment or time served.',x=>['Prison sentence','Financial sanction','Financial sanction paid','Civil judgment paid'].includes(x.outcome)],
 unresolved:['Unresolved accounting','These records document an amount without resolving the counterpart, reconciliation or final recipient.',x=>x.outcome==='Accounting unresolved']
};
const matchOutcome=(x,k)=>Object.hasOwn(groups,k)?groups[k][2](x):k==='known'?x.outcome!=='Not assessed':k===x.outcome;
options('outcome','All outcomes',[...Object.entries(groups).map(([k,[title]])=>[k,title]),['known','All assessed outcomes'],...pairs(cards.map(x=>x.outcome))]);
$('shortcuts').innerHTML=Object.entries(groups).map(([k,[title]])=>'<button data-out="'+k+'">'+esc(title)+' <b>'+fmt(cards.filter(x=>matchOutcome(x,k)).length)+'</b></button>').join('');
options('area','All areas',pairs(cards.map(x=>x.area)));options('basis','All evidence',pairs(cards.map(x=>x.basis)));
options('actor','All names',pairs(cards.flatMap(x=>x.actors)));
options('legal','All statuses',pairs(cards.map(x=>x.legal_status)).map(([v,k])=>[v,neutral[k]||k]));
options('coord','All connections',pairs(cards.map(x=>x.coordination)).map(([v,k])=>[v,k==='None'?'No link assessed':k]));
options('ds','All collections',Object.entries(data.groups).sort((a,b)=>a[1].localeCompare(b[1])));
$('legend').innerHTML=Object.values(data.topics).map(([n,t])=>'<div><dt>'+esc(n)+'</dt><dd>'+esc(t)+'</dd></div>').join('');
$('coverage').textContent=fmt(nc)+' reviewed cards link '+fmt(data.coverage.records_on_cards)+' different database records. All claim rows, evidence questions and ledger entries remain searchable alongside map records cited on cards. Other map material stays in the full database.';
$('nc').textContent=fmt(nc);$('nr').textContent=fmt(rows.length);
const fields=['outcome','area','basis','actor','legal','coord'],rawFields=['ds','cover','kind'],all=[...fields,...rawFields,'sort'];
let raw=false,active='',pinned='',filters=[],limit=65,hits=[],listMode=false,timer;
const mobile=()=>matchMedia('(max-width:745px)').matches;
const tagsOrder=['crime','conflict','benefit','coordination','conspiracy','money','reporting','oversight','power','harm'];
const current=()=>raw?original:by;

function state(){
 const p=new URLSearchParams();if(raw)p.set('view','records');
 if(active)p.set(raw?'record':'case',active);
 if(pinned&&!raw)p.set('compare',pinned);
 if(filters.length&&!raw)p.set('topics',filters.join(','));
 if($('q').value.trim())p.set('q',$('q').value.trim());
 for(const k of [...(raw?rawFields:fields),'sort'])if($(k).value)p.set(k,$(k).value);
 return p.toString()
}
function storeURL(push=false){
 const h='#'+state();if(h===location.hash)return;
 try{history[push?'pushState':'replaceState'](null,'',h)}catch(e){location.hash=h}
}
function resetForm(keepSearch=false){all.forEach(k=>$(k).value='');if(!keepSearch)$('q').value='';filters=[];pinned='';limit=65;active='';listMode=false}
function restore(){
 resetForm();const p=new URLSearchParams(location.hash.slice(1));
 raw=p.get('view')==='records'||p.has('record');active=p.get(raw?'record':'case')||'';
 for(const k of all)if(p.has(k))$(k).value=p.get(k);
 $('q').value=p.get('q')||'';
 filters=uniq((p.get('topics')||'').split(',').filter(x=>tagsOrder.includes(x)));
 pinned=by.has(p.get('compare'))&&!raw?p.get('compare'):'';
 if(active&&!current().has(active)){active='';notice('This identifier is unavailable. Showing matching records.')}
 listMode=!active&&mobile();draw(false);
 if(p.has('case')||p.has('record'))requestAnimationFrame(()=>{if(mobile())$('desk').scrollIntoView()})
}
function matches(){
 const terms=norm($('q').value).split(' ').filter(Boolean),opt=Object.fromEntries(all.map(k=>[k,$(k).value]));
 const key=$('q').value.trim().toLowerCase(),exact=raw&&key&&rows.some(r=>r.id.toLowerCase()===key||r.item_id.toLowerCase()===key);
 let set=(raw?rows:cards).filter(x=>{
  if(raw){
   if(exact && x.id.toLowerCase()!==key && x.item_id.toLowerCase()!==key)return false;
   if(opt.ds&&opt.ds!==x.dataset)return false;
   if(opt.kind&&opt.kind!==({'financial_ledger':'financial','evidence_questions':'questions','map_relationships':'relationships','map_nodes':'nodes'}[x.dataset]||'claims'))return false;
   if(opt.cover&&(opt.cover==='linked')!==links.has(x.item_id))return false
  }else if((opt.outcome && !(matchOutcome(x,opt.outcome)))||(opt.area&&opt.area!==x.area)||(opt.basis&&opt.basis!==x.basis)||(opt.actor&&!x.actors.includes(opt.actor))||(opt.legal&&opt.legal!==x.legal_status)||(opt.coord&&opt.coord!==x.coordination)) return false;
  return terms.every(t=>content.get(uid(x)).includes(t))
 });
 if(!raw){
  $('topicList').innerHTML=tagsOrder.map(k=>{
   const selected=filters.includes(k),other=filters.filter(t=>t!==k);
   const count=set.filter(x=>[...other,k].every(t=>topics(x).includes(t))).length;
   return '<button data-tag="'+k+'" aria-pressed="'+selected+'">'+labels[k]+'<small>'+count+'</small></button>'
  }).join('');
  if(filters.length)set=set.filter(x=>filters.every(t=>topics(x).includes(t)))
 }
 if(opt.sort)set.sort((a,b)=>{
  if(opt.sort==='status')return posture(a).localeCompare(posture(b))||a.title.localeCompare(b.title);
  if(opt.sort==='title')return a.title.localeCompare(b.title);
  let v=years.get(uid(a)),w=years.get(uid(b));
  return (!v||!w)?(v? -1:w?1:0):(opt.sort==='early'?v-w:w-v)
 });
 return set
}
const link=(u,t)=>'<a target="_blank" rel="noopener noreferrer" href="'+esc(u)+'">'+esc(t)+'</a>';
const shortLink=x=>isCase(x)?x.url:data.base+'#record='+encodeURIComponent(x.item_id);
function source(i){
 const s=sources[i];let u;try{u=new URL(s.url)}catch(e){return ''}
 const host=u.hostname.replace(/^www\./,''),part=u.hash.match(/page=(\d+)/),file=u.pathname.split('/').filter(Boolean).pop()||'';
 let title=s.title&&s.title!==host?clip(s.title,123):file.replace(/[-_]/g,' ');
 if(!title||/^https?:/.test(title))title='Open record';
 const page=part?' · p. '+part[1]:'';
 return '<div class="source">'+link(s.url,host+page+' · '+title)+(s.locator?'<small>'+esc(s.locator)+'</small>':'')+'</div>'
}
const peek=(id,t)=>'<button class="peek" data-go="'+esc(id)+'">'+esc(t)+'</button>';
function cite(x){
 const records=recordsOf(x);
 return '<details><summary>Evidence and source links <small>('+sourceIDs(x).length+')</small></summary>'+x.sources.map(source).join('')+records.map(r=>
 '<details><summary>'+esc(r.id)+' · '+esc(clip(r.title))+'</summary><p>'+esc(r.fact)+'</p>'+(r.limit?'<p>'+esc(r.limit)+'</p>':'')+r.sources.map(source).join('')+peek(r.item_id,'Show full record and related cards')+'</details>').join('')+'</details>'
}
const topicButton=k=>'<button data-only="'+k+'">'+esc(labels[k])+'</button>';
const dl=(entries)=>'<dl>'+entries.filter(e=>e[1]).map(([a,b])=>'<div><dt>'+esc(a)+'</dt><dd>'+esc(b)+'</dd></div>').join('')+'</dl>';
function action(x){
 const id=esc(uid(x));return '<div class="actions"><button class="main" data-copy="'+id+'">Copy brief</button><button data-url="'+id+'">Copy link</button>'+(isCase(x)?'<button data-compare="'+id+'">'+(pinned===uid(x)?'Unpin':pinned?'Keep this one':'Compare')+'</button>':'')+'</div>'
}
function auditTable(x){
 const s=x.schedule;
 if(!s || !s.rows)return '';
 const scale=['xvi-sales','powerus-quarter','dominari-price'].includes(x.issue_id);
 const amount=row=>Number(row.at(-2).replaceAll(',',''));
 const peak=scale?Math.max(...s.rows.map(amount)):0;
 const bar=(row,j)=>peak>0&&j===s.cols.length-1?'<span aria-hidden="true" style="display:block;height:4px;background:#197769;margin:3px 0 0 auto;width:'+String(100*amount(row)/peak)+'%"></span>':'';
 const entries=s.rows.map(row=>'<tr>'+row.slice(0,-1).map((z,j)=>j===0?'<th scope="row">'+link(row.at(-1),z)+'</th>':'<td>'+esc(z)+bar(row,j)+'</td>').join('')+'</tr>').join('');
 return '<section class="auditTable"><table><caption>'+esc(s.title)+'</caption><thead><tr>'+s.cols.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+entries+'</tbody></table><small>'+esc(s.note)+'</small></section>'
}
function worksheet(x){
 const a=x.group_id==='tandem-selection'?['award-counts.csv','Download seven offer-count records']:['logix-order','vulcan-before','vulcan-request','vulcan-waiver'].includes(x.issue_id)?['prime-checks.csv','Download the 15 prime contract records']:['xvi-warrants','xvi-sales','xvi-continuity','american-ventures'].includes(x.issue_id)?['series-xvi-sales.csv','Download all 17 sales']:['tandem-orders','tandem-linkage'].includes(x.issue_id)?['tandem-actions.csv','Download the seven federal actions']:['catahoula-open','catahoula-control'].includes(x.issue_id)?['catahoula-control.csv','Download all 22 fund comparisons']:null;
 return a?'<p><a download href="./'+a[0]+'">'+a[1]+' (CSV)</a></p>':''
}
const comparisons={
 'tandem-offers':['tandem-exclusion','See the document that should name the excluded source'],
 'tandem-exclusion':['tandem-offers','Compare the reported offer counts'],
 'tandem-inquiry':['tandem-offers','Check the award chronology'],
 'logix-order':['powerus-supplier','Compare the two private orders'],
 'vulcan-request':['vulcan-waiver','Compare Defense and Commerce decisions'],
 'vulcan-waiver':['vulcan-request','Compare the reported loan referral'],
 'vulcan-before':['vulcan-request','Compare the investment timeline'],
 'dominari-price':['dominari-exercises','Compare the later warrant prices'],
 'dominari-exercises':['dominari-price','Check the initial purchase amounts'],
 'dominari-buyback':['dominari-exercises','Check the last holder counts'],
 'xtend-adviser':['av-funds','Compare American Ventures series'],
 'xtend-records':['xtend-adviser','See the later investor disclosures'],
 'xtend-split':['xtend-adviser','Separate fees from the placement'],
 'xvi-warrants':['xvi-continuity','Reconcile the share counts'],
 'xvi-sales':['av-funds','Compare the subscription amounts'],
 'xvi-continuity':['xvi-warrants','Check both warrant classes'],
 'tandem-linkage':['tandem-orders','Compare the three obligations'],
 'tandem-orders':['tandem-linkage','See the unmatched financial records'],
 'powerus-supplier':['umac-advisory','See the supplier’s advisory award'],
 'umac-advisory':['powerus-supplier','Compare the supplier balances'],
 'powerus-revenue':['powerus-quarter','Check the quarterly figures'],
 'powerus-quarter':['powerus-revenue','Check nine-month revenue'],
 'av-adviser':['dominari-interests','Compare the two advisers'],
 'dominari-interests':['av-adviser','Check the fund’s adviser'],
 'powerus-bridge':['powerus-bonuses','Trace the financing bonus'],
 'powerus-bonuses':['powerus-bridge','Compare loan and repayment'],
 'dominari-roles':['placement-agents','See broker fees'],
 'placement-agents':['dominari-roles','See broker ownership'],
 'american-ventures':['xvi-sales','See the earlier stock sales'],
 'av-funds':['av-adviser','Check the fund disclosure']
};
function otherSide(x){
 const pair=comparisons[x.issue_id];
 return pair&&!(pinned&&active!==pinned)?'<p><button type="button" class="who" data-pair="'+pair[0]+'">'+esc(pair[1])+'</button></p>':''
}
function card(x){
 const name=x.actors.map(y=>'<button class="who" data-actor="'+esc(y)+'">'+esc(y)+'</button>').join(' · ');
 const related=cards.filter(t=>t.issue_id!==x.issue_id&&(t.group_id===x.group_id||t.refs.some(i=>x.refs.includes(i))));
 const blocks=[['Legal status',x.legal_status==='Criminal charge'?'Criminal charge · '+x.disposition:(x.disposition||standard(x.legal_status))],['Outcome',x.outcome==='Not assessed'?'':x.outcome],['Connection',standard(x.coordination)]].filter(z=>z[1]);
 return '<article data-key="'+x.issue_id+'"><div class="kicker">'+esc(x.area)+' &nbsp; / &nbsp; '+x.year+' &nbsp; / &nbsp; '+esc(x.basis)+'</div><h2>'+esc(x.title)+'</h2>'+
 (blocks.length?'<div class="posture">'+blocks.map(z=>'<div><b>'+z[0]+'</b>'+esc(z[1])+'</div>').join('')+'</div>':'')+
 '<p class="fact">'+esc(x.finding)+'</p>'+otherSide(x)+'<p class="by">'+name+'</p>'+
 dl([['What happened next',x.effect]])+auditTable(x)+worksheet(x)+dl([['Decision maker or record',x.authority],['At stake',x.stake],['What this leaves open',x.qualification],['Next record',x.next_record]])+
 '<div class="tags">'+topics(x).map(topicButton).join(' · ')+'</div>'+action(x)+cite(x)+
 (related.length?'<div class="related"><strong>Read alongside</strong>'+related.map(v=>peek(v.issue_id,v.title)).join('')+'</div>':'')+
 '<p class="outside">Reviewed '+x.reviewed_on+' · '+esc(x.issue_id)+'</p></article>'
}
function record(r){
 const rel=links.get(r.item_id)||[];
 return '<article data-key="'+esc(r.item_id)+'"><div class="kicker">'+esc(data.groups[r.dataset])+' / '+esc(r.id)+'</div><h2>'+esc(r.title)+'</h2><p class="by">'+esc([r.date,r.who].filter(Boolean).join(' · '))+'</p><p class="fact">'+esc(r.fact)+'</p>'+
 dl([['Source status',r.source_status],['Scope',r.limit],['Next record',r.next_record]])+action(r)+
 '<div class="related"><strong>'+(rel.length?'Related issue cards':'No reviewed card yet')+'</strong>'+rel.map(k=>peek(k,by.get(k).title)).join('')+'</div><details open><summary>Sources</summary>'+r.sources.map(source).join('')+'</details></article>'
}
function list(){
 const at=hits.findIndex(x=>uid(x)===active);
 if(at>=limit)limit=at+30;
 const base=Math.max(0,Math.min(at-15,limit-120));
 $('list').innerHTML=(base>0?'<button class="more" id="begin">First matches ↑</button>':'')+hits.slice(base,limit).map(x=>'<button class="hit" data-select="'+esc(uid(x))+'" aria-current="'+(uid(x)===active)+'"><i>'+esc(isCase(x)?x.area+' · '+x.year:data.groups[x.dataset]+' · '+x.id)+'</i><b>'+esc(clip(x.title,116))+'</b><i>'+esc(clip(posture(x).replaceAll('_',' '),56))+'</i></button>').join('')+(hits.length>limit?'<button class="more" id="more">Show the next '+Math.min(45,hits.length-limit)+'</button>':'');
}
function show(){
 const x=current().get(active),pos=hits.findIndex(y=>uid(y)===active),two=!!(pinned&&active!==pinned&&!raw);
 $('desk').classList.toggle('aslist',listMode);$('preview').classList.toggle('two',two);
 $('pending').hidden=!pinned||raw;
 if(pinned)$('pending').innerHTML='Comparing with <b>'+esc(by.get(pinned).title)+'</b>. '+(two?'':'Choose another issue from the list. ')+'<button id="cancel">End comparison</button>';
 if(!x){$('preview').innerHTML='';return}
 let mob='<div id="mobile"><button id="back">← Results</button><span>'+fmt(pos+1)+' / '+fmt(hits.length)+'</span><button id="prior" '+(pos===0?'disabled':'')+'>Prev</button><button id="next" '+(pos+1>=hits.length?'disabled':'')+'>Next</button></div>';
 $('preview').innerHTML=mob+(two?card(by.get(pinned)):'')+(raw?record(x):card(x));
 if(!listMode&&!mobile()){
  const k=$('list').querySelector('[aria-current=true]');if(k){let a=k.getBoundingClientRect(),b=$('list').getBoundingClientRect();if(a.top<b.top||a.bottom>b.bottom)$('list').scrollTop+=a.top-b.top}
 }
}
function draw(save=true,push=false){
 $('shortcuts').hidden=raw;
 document.querySelectorAll('[data-out]').forEach(b=>b.setAttribute('aria-pressed',String($('outcome').value===b.dataset.out)));
 $('rawFilters').hidden=!raw;$('cardFilters').hidden=raw;$('topicList').hidden=raw;
 $('cases').setAttribute('aria-pressed',!raw);$('records').setAttribute('aria-pressed',raw);
 hits=matches();if(!hits.some(x=>uid(x)===active))active=hits.length?uid(hits[0]):'';
 $('hits').textContent=fmt(hits.length)+' of '+fmt(raw?rows.length:nc)+(raw?' records':' cards')+(filters.length>1&&!raw?' · all selected topics':'');
 $('outcomeNote').hidden=raw||!$('outcome').value;
 $('outcomeNote').textContent=groups[$('outcome').value]?.[1]||($('outcome').value==='Not assessed'?'An unassessed outcome says nothing about whether anyone was punished.':'The outcome covers the named decision only. Check the card for other consequences.');
 $('desk').hidden=!hits.length;$('empty').hidden=!!hits.length;$('export').disabled=!hits.length;
 list();show();if(save)storeURL(push)
}
function changed(){limit=65;listMode=mobile();active='';$('list').scrollTop=0;draw()}
function choose(id,reset=false){
 if(reset){let hold=pinned;resetForm();raw=!by.has(id);if(!raw)pinned=hold}
 active=id;listMode=false;draw(true,true);if(mobile()||$('desk').getBoundingClientRect().top<0)$('desk').scrollIntoView()
}
function notice(t){clearTimeout(timer);$('announce').textContent=t;$('announce').hidden=false;timer=setTimeout(()=>$('announce').hidden=true,2550)}
async function copy(t){
 try{await navigator.clipboard.writeText(t);notice('Copied')}
 catch(e){const d=$('manual');d.querySelector('textarea').value=t;d.showModal();d.querySelector('textarea').select()}
}
function brief(x){
 const parts=isCase(x)?[x.title,x.disposition||standard(x.legal_status)||x.basis,x.finding,x.effect,x.stake,x.qualification,'Next check — '+x.next_record]:[x.title,x.date,x.fact,x.limit,x.next_record];
 const base=shortLink(x),u=sourceIDs(x).map(i=>sources[i].url).find(u=>u.length<285)||'';
 let v=parts.filter(Boolean).join('\n\n');return clip(v,1960-base.length-u.length)+'\n\n'+base+(u?'\n'+u:'')
}
function download(){
 const records=hits.map(x=>isCase(x)?{id:x.issue_id,year:x.year,area:x.area,title:x.title,topics:topics(x).join(' | '),basis:x.basis,legal_status:x.legal_status,outcome:x.outcome,authority:x.authority,effect:x.effect,coordination:x.coordination,disposition:x.disposition,actors:x.actors.join(' | '),finding:x.finding,stake:x.stake,qualification:x.qualification,next_record:x.next_record,records:x.refs.join(' | '),link:shortLink(x),sources:uniq(sourceIDs(x).map(i=>sources[i].url)).join(' | ')}:{id:x.item_id,title:x.title,period:x.date,status:x.source_status,detail:x.fact,scope:x.limit,next_record:x.next_record||'',cards:(links.get(x.item_id)||[]).join(' | '),link:shortLink(x),sources:x.sources.map(i=>sources[i].url).join(' | ')});
 const cell=v=>{let t=String(v);if(/^\s*[=+\-@]/.test(t))t="'"+t;return '"'+t.replaceAll('"','""')+'"'};
 const csv=[Object.keys(records[0]),...records.map(x=>Object.values(x))].map(a=>a.map(cell).join(',')).join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));a.download='PrisonRecords-'+(raw?'records':'issues')+'-'+hits.length+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
$('q').oninput=changed;all.forEach(k=>$(k).onchange=()=>{if(k==='sort'){listMode=mobile();active='';limit=65;draw()}else changed()});
document.addEventListener('click',e=>{
 const t=e.target.closest('button');if(!t)return;let d=t.dataset,id=t.id;
 if(d.out){$('outcome').value=$('outcome').value===d.out?'':d.out;changed();return}
 if(d.tag){filters=filters.includes(d.tag)?filters.filter(k=>k!==d.tag):[...filters,d.tag];changed();return}
 if(d.select){choose(d.select);return}
 if(d.pair&&by.has(d.pair)){pinned=active;choose(d.pair,true);return}
 if(d.go){choose(d.go,true);return}
 if(d.only||d.actor){resetForm();if(d.actor)$('actor').value=d.actor;else filters=[d.only];changed();$('q').scrollIntoView();return}
 if(d.copy||d.url){let x=current().get(d.copy||d.url);copy(d.url?shortLink(x):brief(x));return}
 if(d.compare){pinned=pinned===d.compare?'':d.compare;listMode=!!pinned&&mobile();show();storeURL(true);$('desk').scrollIntoView();return}
 if(id==='cases'||id==='records'){if(raw===(id==='records'))return;raw=id==='records';resetForm(true);changed();return}
 if(id==='reset'||id==='recover'){resetForm();changed();$('q').focus();return}
 if(id==='share')copy(data.base+'#'+state());
 if(id==='export')download();
 if(id==='help'){$('guide').open=true;$('guide').scrollIntoView()}
 if(id==='cancel'){pinned='';show();storeURL(true)}
 if(id==='back'){listMode=true;show();$('desk').scrollIntoView()}
 if(id==='next'||id==='prior'){let x=hits[hits.findIndex(y=>uid(y)===active)+(id==='next'?1:-1)];if(x)choose(uid(x))}
 if(id==='begin'){limit=65;active=uid(hits[0]);list();show();$('list').scrollTop=0;storeURL()}
 if(id==='more'){limit+=65;list()}
});
window.addEventListener('popstate',restore);restore()
