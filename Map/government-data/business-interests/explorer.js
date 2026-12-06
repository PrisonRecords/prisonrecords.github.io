'use strict';
const $ = id => document.getElementById(id);
const focusStates = ['Alabama','Arizona','Arkansas','Florida','Georgia','Louisiana','Tennessee','Texas'];
const views = {
  portfolios: ['Portfolios','Officials ranked by distinct reported LLC names. Positions, assets and vehicles may overlap. Filing coverage differs by official. Select a name to explore its map or open the disclosures to see the holder and dates.','official-portfolios.csv'],
  observations: ['Disclosures','Each row preserves the holder, relationship, reporting period and source wording. A position may have ended before the form was filed.','observations.csv'],
  clusters: ['Shared names','These labels recur for different people. Compare the sources, roles, dates and legal identities before drawing a connection.','data.json'],
  cases: ['Bill reviews','Read the operative provision alongside the disclosure and the limits of the evidence. The reviews cover selected bills.','data.json'],
  screen: ['Congressional screen','Topic matches compare sponsors’ disclosed company labels with bill titles and available summaries. Open the bill and filing to evaluate each lead.','legislative-screen.json'],
  coverage: ['Office coverage','Look up an office to see its review status, including seats with no published observations.','coverage.csv']
};
const scopes = [['','All offices'],['focus-senators','Eight-state U.S. senators'],['focus-governors','Eight governors'],...['US House','US Senate','State House','State Senate','Governor','Federal executive','State executive'].map(s=>[s,s])];
let data, people, observationsBySeat, view='observations', page=0;
const pageSize=30;
const num=n=>Number(n||0).toLocaleString('en-US');
const norm=s=>String(s??'').toLocaleLowerCase().replace(/\s+/g,' ').trim();
function node(tag, text, className) {
  const n=document.createElement(tag);
  if(text!==undefined && text!==null) n.textContent=text;
  if(className) n.className=className;
  return n;
}
function link(label,url) {
  if(!url) return node('span',label);
  let dest;
  try { dest=new URL(url,location.href); } catch { return node('span',label); }
  if(!['http:','https:'].includes(dest.protocol)) return node('span',label);
  const a=node('a',label); a.href=dest.href; return a;
}
function mapLink(label,id) {
  return id?link(label,'../../map.html#'+new URLSearchParams({view:'local',center:id})):node('span',label);
}
function option(target,value,label) { const o=node('option',label);o.value=value;target.append(o); }
function personLine(id,name) {
  const c=people.get(id)||{};
  const box=node('div');box.append(mapLink(name||c.person||id||'Unresolved seat',id));
  if(c.office||c.scope||c.state) box.append(node('span',[c.office||c.scope,c.state].filter(Boolean).join(' · '),'sub'));
  return box;
}
function pair(main,detail) {
  const div=node('div');div.append(main instanceof Node?main:node('span',main||'—'));
  if(detail) div.append(node('span',detail,'sub'));
  return div;
}
function table(headers,rows) {
  const wrap=node('div',null,'scroll'); const t=node('table'); const h=t.createTHead().insertRow();
  headers.forEach(x=>{const th=node('th',x);th.scope='col';h.append(th);});
  const b=t.createTBody(); rows.forEach(row=>{const tr=b.insertRow();row.forEach(v=>{tr.insertCell().append(v instanceof Node?v:node('span',v||'—'));});});
  wrap.append(t);return wrap;
}
function period(r) {
  if(/historical index|archiv/i.test(r.tier||'')) return 'archive';
  if(/present|ongoing|current/i.test(r.to_date||'')) return 'open';
  if(r.to_date && /\d/.test(r.to_date)) return 'ended';
  return 'dated';
}
function timing(r) {
  const range=r.from_date||r.to_date?[r.from_date||'Start unspecified',r.to_date||'End unspecified'].join(' – '):'';
  return pair(String(r.year||'Unspecified'),range||(period(r)==='archive'?'Historical index':''));
}
function writeHash() {
  const p=new URLSearchParams({view});
  for(const [key,id] of [['query','query'],['scope','scope'],['state','state'],['period','period']]) if($(id).value && (key!=='period'||view==='observations')) p.set(key,$(id).value);
  if(page) p.set('page',String(page+1));
  history.replaceState(null,'','#'+p);
}
function readHash() {
  const p=new URLSearchParams(location.hash.slice(1));view=Object.hasOwn(views,p.get('view'))?p.get('view'):'observations';
  for(const k of ['query','scope','state','period']) $(k).value=p.get(k)||'';
  page=Math.max(0,Math.trunc(Number(p.get('page'))||1)-1);render();
}
function scopeMatches(r,state,scope) {
  if(state && r.state!==state) return false;
  if(!scope) return true;
  if(scope==='focus-senators'||scope==='focus-governors') return focusStates.includes(r.state)&&r.scope===(scope==='focus-senators'?'US Senate':'Governor');
  return r.scope===scope;
}
function makeCard(title) {const x=node('article',null,'card');x.append(node('h3',title));return x;}
function addSection(parent,label,text) {
  if(!text) return;const p=node('p');p.append(node('strong',label+' '),document.createTextNode(text));parent.append(p);
}
function caseCard(r) {
  const a=makeCard([r.bill,r.title].filter(Boolean).join(' · '));
  const p=node('p');p.append(personLine(r.person_id,r.person));a.append(p,node('p',[r.legislative_role,r.classification].filter(Boolean).join(' · '),'sub'));
  addSection(a,'Provision.',r.operative_provision);addSection(a,'Disclosed interest.',r.business_evidence);addSection(a,'Limits.',r.evidence_limit);
  const list=node('div',null,'sources');(r.record_sources||[]).forEach((u,i)=>{const parsed=typeof u==='string'?u:u.url;if(parsed) list.append(link('Source '+(i+1)+' · '+new URL(parsed).hostname.replace(/^www\./,''),parsed));});a.append(list);return a;
}
function clusterCard(r) {
  const a=makeCard(r.entity);a.append(node('p',[num(r.people.length)+' people',r.status].filter(Boolean).join(' · '),'sub'));
  const ul=node('ul');for(const m of r.people){const li=node('li');li.append(mapLink(m.person,m.seat_id));if(m.relation) li.append(document.createTextNode(' · '+m.relation));ul.append(li);}a.append(ul);
  const b=node('button','See matching disclosures');b.addEventListener('click',()=>{view='observations';$('query').value=r.entity;$('scope').value='';$('state').value='';$('period').value='';page=0;render();});a.append(b);return a;
}
function hitCard(r) {
  const a=makeCard(r.bill+' · '+r.title);a.append(personLine(r.seat_id));a.append(link('Bill and legislative history',r.source));
  const sponsor=data.bills.people[r.seat_id];
  if(sponsor) a.append(node('p',num(sponsor.hits)+' matching bills among '+num(sponsor.bills)+' sponsored bills. Summaries available for '+num(sponsor.with_summary)+'.','sub'));
  for(const [topic,matches] of Object.entries(r.matches||{})){
    const d=node('details');d.append(node('summary',topic+' · '+num(matches.length)+' matching filing '+(matches.length===1?'entry':'entries')));
    const ul=node('ul');for(const m of matches){const li=node('li');li.append(link(m.entity,m.filing),document.createTextNode(' · '+[m.holder,m.relation].filter(Boolean).join(' · ')));ul.append(li);}d.append(ul);
    const peer=r.peer_comparison?.[topic];if(peer)d.append(node('p',num(peer[0])+' of '+num(peer[1])+' bills sponsored by other members of the same party and chamber mention this topic.','sub'));a.append(d);
  }
  return a;
}
function metrics() {
  const s=data.stats;
  $('clusterMeasure').textContent='Across the House and Senate records reviewed, '+num(s.federal_repeated_nonvehicle_llc_names)+' of '+num(s.federal_nonvehicle_llc_names)+' distinct LLC names appears for more than one lawmaker after setting aside named reporting vehicles and account providers. Including those categories, '+num(s.federal_repeated_llc_names)+' of '+num(s.federal_llc_names)+' names recur. This measures overlap in the records covered. It cannot estimate common ownership across Congress.';
  const unique=new Set(data.observations.map(x=>x.seat_id).filter(Boolean));
  const values=[[data.coverage.length,'Office records in scope'],[unique.size,'Officials with observations'],[data.observations.length,'Disclosure observations'],[data.clusters.length,'Names shared across people']];
  for(const [v,k] of values){const x=node('div',null,'metric');x.append(node('strong',num(v)),node('span',k));$('metrics').append(x);}
}
function render() {
  const [title,desc,download]=views[view];$('sectionTitle').textContent=title;$('explanation').textContent=desc;
  $('download').href=download;$('download').textContent=download.endsWith('csv')?'Download CSV':'Download JSON';
  $('periodLabel').hidden=view!=='observations';
  for(const b of $('tabs').children){if(b.dataset.view===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');}
  const q=norm($('query').value),scope=$('scope').value,state=$('state').value,when=$('period').value;
  const comparable=s=>norm(s).replace(/[^a-z0-9]+/g,' ').trim();
  const includes=(...vals)=>!q||comparable(vals.flat().join(' ')).includes(comparable(q));
  const accept=(id)=>scopeMatches(people.get(id)||{},state,scope);
  let records,element;
  if(view==='observations'){
    records=data.observations.filter(r=>scopeMatches(r,state,scope)&&(!when||period(r)===when)&&includes(r.person,r.entity,r.holder,r.relation,r.role,r.seat_id,r.year,r.state,r.tier));
    element=rows=>table(['Company','Official','Relationship and holder','Filing period','Evidence'],rows.map(r=>[pair(mapLink(r.entity,r.record_id),r.percent!==null && r.percent!==undefined && r.percent!==''?'Reported interest '+String(r.percent).replace(/%$/,'')+'%':''),personLine(r.seat_id,r.person),pair(r.relation,[r.holder,r.role,r.through&&'Through '+r.through].filter(Boolean).join(' · ')),timing(r),pair(link(r.locator||'Open filing',r.source),r.tier)]));
  } else if(view==='portfolios'){
    records=data.portfolios.filter(r=>scopeMatches(r,state,scope)&&includes(r.person,r.state,r.scope,r.seat_id));
    element=rows=>table(['Official','Distinct LLC names','Names with a position or role','Named vehicles or providers','Filing periods','Disclosures'],rows.map(r=>[
      personLine(r.seat_id,r.person),num(r.labels),num(r.positions),num(r.vehicles),r.periods,
      link('View '+num(r.observations)+' observations','#'+new URLSearchParams({view:'observations',query:r.seat_id}))
    ]));
  } else if(view==='coverage'){
    records=data.coverage.filter(r=>scopeMatches(r,state,scope)&&includes(r.person,r.office,r.scope,r.state,r.status,r.seat_id));
    element=rows=>table(['Official or seat','Review status','Observations','Source'],rows.map(r=>[personLine(r.seat_id,r.person),pair(r.status,r.roster_status),String(observationsBySeat.get(r.seat_id)||0),r.source?link('Open record',r.source):'—']));
  } else if(view==='clusters'){
    const stats=data.stats||{};
    if(stats.federal_llc_names) $('explanation').textContent+=' In Congress, '+num(stats.federal_repeated_llc_names)+' of '+num(stats.federal_llc_names)+' distinct LLC labels recur across officials in this dataset. Excluding named investment vehicles and account providers, '+num(stats.federal_repeated_nonvehicle_llc_names)+' of '+num(stats.federal_nonvehicle_llc_names)+' labels recur.';
    records=data.clusters.filter(r=>r.people.some(m=>accept(m.seat_id))&&includes(r.entity,r.status,...r.people.map(m=>m.person)));
    element=rows=>rows.map(clusterCard);
  } else if(view==='cases'){
    records=data.cases.filter(r=>accept(r.person_id)&&includes(r.person,r.entity,r.bill,r.title,r.classification,r.operative_provision));
    element=rows=>rows.map(caseCard);
  } else {
    records=data.bills.hits.filter(r=>accept(r.seat_id)&&includes(r.bill,r.title,r.seat_id,people.get(r.seat_id)?.person,...Object.keys(r.matches||{}),...Object.values(r.matches||{}).flat().map(m=>m.entity)));
    const t=data.bills.totals;
    if(t) $('explanation').textContent+= ' The archive contains '+num(t.hr+t.s)+' House and Senate bills. '+num(t.hr_summary+t.s_summary)+' have summaries. '+num(Object.values(data.bills.people).reduce((total,r)=>total+(r.bills||0),0))+' bills have a primary sponsor on the mapped roster. The comparison uses those sponsors and the published rules.';
    element=rows=>rows.map(hitCard);
  }
  const count=records.length;const pages=Math.max(1,Math.ceil(count/pageSize));page=Math.min(page,pages-1);
  $('resultCount').textContent=num(count)+' '+(count===1?'result':'results')+(count?' · Showing '+num(page*pageSize+1)+'–'+num(Math.min((page+1)*pageSize,count)):'');
  const els=count?element(records.slice(page*pageSize,(page+1)*pageSize)):node('p','No matching records. Try a different name, office, state or period.','empty');
  $('results').replaceChildren(...(Array.isArray(els)?els:[els]));$('pagination').replaceChildren();
  if(pages>1){const nav=node('div',null,'pages');for(const [label,step] of [['Previous',-1],['Next',1]]){
    if(step===1)nav.append(node('span','Page '+num(page+1)+' of '+num(pages)));
    const b=node('button',label);b.disabled=page+step<0||page+step>=pages;b.onclick=()=>{page+=step;render();$('sectionTitle').scrollIntoView();};nav.append(b);
  }$('pagination').append(nav);}
  writeHash();
}
async function init() {
  try{
    const response=await fetch('data.json');if(!response.ok)throw Error('data');
    data=await response.json();people=new Map(data.coverage.map(c=>[c.seat_id,c]));observationsBySeat=new Map();
    for(const r of data.observations){observationsBySeat.set(r.seat_id,(observationsBySeat.get(r.seat_id)||0)+1);if(!people.has(r.seat_id))people.set(r.seat_id,r);}
    for(const [v,label] of scopes)option($('scope'),v,label);
    [...new Set([...people.values()].map(c=>c.state).filter(Boolean))].sort().forEach(s=>option($('state'),s,s));
    for(const [key,[label]] of Object.entries(views)){const b=node('button',label);b.dataset.view=key;b.onclick=()=>{view=key;page=0;render();};$('tabs').append(b);}
    for(const k of ['query','scope','state','period'])$(k).addEventListener(k==='query'?'input':'change',()=>{page=0;render();});
    window.addEventListener('hashchange',readHash);metrics();readHash();
  }catch(e){$('resultCount').textContent='The explorer could not load. The downloadable registers are available below.';console.error(e);}
}
init();
