"use strict";
const $=id=>document.getElementById(id),D=window.RECORDS,P=window.PORTRAITS,C=new Map(D.cards.map(c=>[c.id,c])),E=new Map(D.edges.map(e=>[e.id,e]));
const META=window.MAP_GROUPS||{groups:{},relation_types:{},default_view:"State ring"};
const net=$('net'),stage=$('stage'),info=$('info'),views=$('view'),field=$('search').querySelector('input');
const routes=Object.keys(D.routes),other=(e,id)=>e.from===id?e.to:e.from;
const adjacency=new Map();for(const e of D.edges){for(const k of new Set([e.from,e.to])){if(!adjacency.has(k))adjacency.set(k,[]);adjacency.get(k).push(e)}}
const related=id=>[...(adjacency.get(id)||[])];
let lens='all',localPage=0,detailPage=0;
const relationType=e=>e.relation_type;
const families=META.relation_groups;
const formerLegacy=new Set(META.former_legacy_ids);
const familyFor=type=>Object.values(families).find(group=>group.types.includes(type));
function eligible(e){
 const type=relationType(e);
 if(lens==='all')return true;
 if(lens==='legacy')return formerLegacy.has(e.id);
 if(lens==='campaign')return ['campaign','campaign_identity','committee_association'].includes(type);
 return lens===type || (families[lens]?.types.includes(type) ?? false);
}
const groupNames=[...new Set(routes.map(k=>META.groups[k]||'Existing research views'))].sort((a,b)=>Number(!a.startsWith('Government overview'))-Number(!b.startsWith('Government overview'))||a.localeCompare(b));
const cats=$('category'),lenses=$('lens');
function setupViews(group,value){views.replaceChildren();const names=group==='all'?groupNames:[group];for(const name of names){let gr=document.createElement('optgroup');gr.label=name;for(const k of routes.filter(k=>(META.groups[k]||'Existing research views')===name)){let op=document.createElement('option');op.value=k;op.textContent=k.replace(/^Government review - /,'');gr.append(op)}if(gr.childNodes.length)views.append(gr)}let op=document.createElement('option');op.value='local';op.textContent='Selected record and neighbors';views.append(op);if([...views.options].some(o=>o.value===value))views.value=value}
function setCategory(group,value){cats.value=group;setupViews(group,value)}
function colorFor(e){return familyFor(relationType(e)).color}

function make(p,t,s,cls){let a=document.createElement(t);if(cls)a.className=cls;if(s!=null)a.textContent=s;p.append(a);return a}
function link(p,t,u){if(!u)return make(p,'span',t);let a=make(p,'a',t);a.href=u;a.rel='noreferrer';return a}
function action(p,t,f,cls){let b=make(p,'button',t,cls);b.onclick=f;return b}
function photo(p,id){let a=P[id];if(!a?.img)return;let i=make(p,'img');i.alt='';i.loading='lazy';i.decoding='async';i.referrerPolicy='no-referrer';i.src=a.img;i.style.borderColor='#839798';i.onerror=()=>{if(!i.parentNode)return;let q=document.createElement('span');q.className='photo-fallback';q.textContent=(C.get(id)?.name||'').split(/[\\s,]+/).filter(Boolean).slice(0,2).map(n=>n[0]).join('').toUpperCase();q.title='Portrait unavailable from its source';i.replaceWith(q)}}
make(cats,'option','All research categories').value='all';for(const n of groupNames)make(cats,'option',n).value=n;
setupViews('all');
$('coverage-strip').textContent=D.cards.length.toLocaleString()+' records · '+D.edges.length.toLocaleString()+' relationships · '+routes.length+' saved views · '+Object.values(P).filter(x=>x.img).length.toLocaleString()+' portrait references';
let credits=$('credits');let creditDetails=credits.closest('details');if(creditDetails){creditDetails.ontoggle=()=>{if(!creditDetails.open||credits.childNodes.length)return;for(let [id,x] of Object.entries(P))if(x.img&&C.has(id)){let l=make(credits,'li');link(l,C.get(id).name+' · '+x.credit,x.url)}}}

let idx=0,center,chosen,pts,edges,s=1,x=0,y=0,drag,stopClick=false;
function transform(){net.style.transform='translate('+x+'px,'+y+'px) scale('+s+')'}
function fit(){
 const a=Object.values(pts),xs=a.map(p=>p[0]),ys=a.map(p=>p[1]),l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);
 s=Math.min(1.25,(stage.clientWidth-18)/(r-l+248),(stage.clientHeight-76)/(b-t+128));x=(stage.clientWidth-s*(l+r))/2;y=(stage.clientHeight+46-s*(t+b))/2;transform()
}
function zoom(f,cx=stage.clientWidth/2,cy=stage.clientHeight/2){let z=Math.max(.015,Math.min(3,s*f));x=cx+(x-cx)*z/s;y=cy+(y-cy)*z/s;s=z;transform()}
$('plus').onclick=()=>zoom(1.45);$('minus').onclick=()=>zoom(1/1.45);$('fit').onclick=fit;
stage.onwheel=e=>{if(e.ctrlKey||e.metaKey)return;e.preventDefault();let a=stage.getBoundingClientRect();zoom(e.deltaY<0?1.16:1/1.16,e.clientX-a.left,e.clientY-a.top)};
stage.onpointerdown=e=>{if(e.target.closest('.zoom'))return;stopClick=false;drag={x,y,a:e.clientX,b:e.clientY}};
stage.onpointermove=e=>{if(!drag)return;let dx=e.clientX-drag.a,dy=e.clientY-drag.b;if(!stopClick&&Math.hypot(dx,dy)<5)return;stopClick=true;stage.setPointerCapture(e.pointerId);x=drag.x+dx;y=drag.y+dy;transform()};
stage.onpointerup=stage.onpointercancel=()=>drag=null;
function sources(p,ss){if(!ss?.length)return;let ul=make(p,'ul');for(let z of ss){let li=make(ul,'li');link(li,z.title,window.mapSourceTarget(z));if(z.locator)make(li,'div',z.locator)}}
function detail(id){
 if(chosen!==id)detailPage=0;chosen=id;let c=C.get(id),a=P[id];info.replaceChildren();
 make(info,'small',c.kind);make(info,'h2',c.name);
 if(a?.img){photo(info,id);make(info,'br');link(make(info,'small',null,'photo-credit'),a.credit,a.url)}else if(c.kind==='Person'){make(info,'small','Portrait not established in this review','photo-credit')}
 if(c.caption)make(info,'b',c.caption);make(info,'p',c.notes)
 let line=make(info,'div',null,'line');action(line,'Center on this',()=>{localPage=0;render(-1,id)},'link');
 link(line,'Record', 'records-search.html#record='+encodeURIComponent(id));link(line,'Search payments','records-search.html#set=ledger&q='+encodeURIComponent(c.name.split(' (')[0]));
 if(c.sources.length){let dd=make(info,'details');make(dd,'summary','Documents · '+c.sources.length);sources(dd,c.sources);dd.open=c.sources.length<=3}
 let allTies=related(id),ties=allTies.filter(eligible);make(info,'h3','Connections · '+ties.length+' of '+allTies.length)
 if(!ties.length)make(info,'p','No relationship of this type is present in the current record set. This is not a finding of no connection.');
 const order=ties.sort((a,b)=>Number(edges.includes(b))-Number(edges.includes(a)));const nPage=Math.max(1,Math.ceil(order.length/25));detailPage=Math.max(0,Math.min(detailPage,nPage-1));
 if(nPage>1){let nav=make(info,'div',null,'detail-nav');let b=action(nav,'Previous',()=>{detailPage--;detail(id)});b.disabled=detailPage===0;make(nav,'small',(detailPage+1)+' / '+nPage);b=action(nav,'Next',()=>{detailPage++;detail(id)});b.disabled=detailPage>=nPage-1}
 for(let e of order.slice(detailPage*25,(detailPage+1)*25)){
  let dest=other(e,id),b=action(info,C.get(dest).name,()=>{if(pts[dest]&&idx!==-1)select(dest);else {localPage=0;render(-1,dest)}},'item');
  make(b,'small',(e.label||'Related record')+' · '+(META.relation_types[relationType(e)]||'Prior research relationship'))
  link(info,'Review this relationship · '+(e.sources.length?'citation attached':'no citation attached'),'relationships.html#edge='+encodeURIComponent(e.id));
  if(e.sources?.length||e.notes){let dd=make(info,'details');make(dd,'summary','Evidence for this link');if(e.notes)make(dd,'p',e.notes);sources(dd,e.sources)}
 }
 info.scrollTop=0;
 for(let b of net.querySelectorAll('button')){let on=b.dataset.id===id;b.classList.toggle('current',on);b.setAttribute('aria-pressed',String(on))}
 for(let path of net.querySelectorAll('line')){let e=E.get(path.dataset.id);path.setAttribute('stroke',colorFor(e));path.setAttribute('opacity',[e.from,e.to].includes(id)?'1':'.55');path.setAttribute('stroke-width',[e.from,e.to].includes(id)?'3':'2');if(relationType(e)==='gap')path.setAttribute('stroke-dasharray','9 5');else if(!e.sources.length||['authority','roster','campaign_identity','committee_association'].includes(relationType(e)))path.setAttribute('stroke-dasharray','2 4')}
 const hash=new URLSearchParams({view:idx<0?'local':routes[idx],id,center,lens,localPage:String(localPage)});history.replaceState(null,'','#'+hash)
}
function select(id){detail(id);if(innerWidth<=900)info.scrollIntoView({block:'start'})}
function render(i,anchor,id){
 idx=i;
 if(i>=0){let category=META.groups[routes[i]]||'Existing research views';if(cats.value!=='all'&&cats.value!==category)setCategory(category,routes[i]);else views.value=routes[i]}
 else views.value='local';
 net.replaceChildren();$('local-nav')?.remove();
 if(i>=0){let r=D.routes[routes[i]];pts={...r.points};edges=r.links.map(v=>E.get(v)).filter(eligible);center=Object.keys(pts)[0]}
 else{
 center=C.has(anchor)?anchor:(chosen||D.cards[0].id);
 let all=related(center).filter(eligible);let ids=[...new Set(all.map(e=>other(e,center)))].filter(k=>k!==center);let count=ids.length, np=Math.max(1,Math.ceil(count/20));localPage=Math.max(0,Math.min(localPage,np-1));ids=ids.slice(localPage*20,localPage*20+20);
 pts={[center]:[0,-170,'Selected record']};
 ids.forEach((k,j)=>{pts[k]=[((j%4)-1.5)*325,Math.floor(j/4)*175,all.find(e=>other(e,center)===k).label]});
 let visible=new Set(Object.keys(pts));edges=all.filter(e=>visible.has(e.from)&&visible.has(e.to));
 if(np>1){let nav=document.createElement('div');nav.id='local-nav';nav.className='detail-nav';$('tip').after(nav);let b=action(nav,'Previous neighbors',()=>{localPage--;render(-1,center,chosen)});b.disabled=localPage===0;make(nav,'small','Neighbor page '+(localPage+1)+' of '+np+' · '+count+' related records');b=action(nav,'Next neighbors',()=>{localPage++;render(-1,center,chosen)});b.disabled=localPage>=np-1}
 }
 if(stage.clientWidth<620&&i>=0&&['State ring','Governors'].includes(routes[i])){
  const coords=[[0,0],[-132,-282],[132,-282],[132,-138],[132,138],[132,282],[-132,282],[-132,138],[-132,-138]];
  pts=Object.fromEntries(Object.entries(pts).map(([k,p],j)=>[k,[...coords[j],p[2]]]));
 }
 let svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('aria-hidden','true');net.append(svg)
 let defs=document.createElementNS(svg.namespaceURI,'defs'),marker=document.createElementNS(svg.namespaceURI,'marker');for(let [k,v] of Object.entries({id:'ev3-arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:6,markerHeight:6,orient:'auto-start-reverse'}))marker.setAttribute(k,v);let arrow=document.createElementNS(svg.namespaceURI,'path');arrow.setAttribute('d','M 0 0 L 10 5 L 0 10 z');arrow.setAttribute('fill','#78acb4');marker.append(arrow);defs.append(marker);svg.append(defs);
 for(let e of edges){let a=pts[e.from],b=pts[e.to];if(!a||!b)continue;let line=document.createElementNS(svg.namespaceURI,'line');for(let [k,v] of Object.entries({x1:a[0],y1:a[1],x2:b[0],y2:b[1],'stroke-width':3,'vector-effect':'non-scaling-stroke'}))line.setAttribute(k,v);line.dataset.id=e.id;if(e.end||e.id.startsWith('ev3-')||e.id.startsWith('mechanism-')){let title=document.createElementNS(svg.namespaceURI,'title');title.textContent=e.label;line.append(title);if(e.end){let dx=b[0]-a[0],dy=b[1]-a[1],cut=1/Math.max(Math.abs(dx)/123,Math.abs(dy)/62);if(cut<0.95){line.setAttribute('x2',b[0]-dx*cut);line.setAttribute('y2',b[1]-dy*cut);line.setAttribute('marker-end','url(#ev3-arrow)')}}}svg.append(line)}
 for(let [key,[cx,cy,caption]]of Object.entries(pts)){
  let c=C.get(key),person=P[key]?.img,b=action(net,null,e=>{if(!stopClick||!e.detail)select(key)},person?'person':'');
  b.dataset.id=key;b.dataset.kind=c.kind;b.style.left=(cx-118)+'px';b.style.top=(cy-55)+'px';b.title=c.name+' · '+caption;b.title+='\n'+related(key).sort((a,b)=>Number(b.id.startsWith('mechanism-'))-Number(a.id.startsWith('mechanism-'))).slice(0,18).map(e=>C.get(other(e,key)).name+' — '+(e.label||'Related record')).join('\n');photo(b,key);
  let routeTitle=i>=0?D.routes[routes[i]].titles?.[key]:null;let title=routeTitle||c.name.replace(' (Trade Name)','');make(b,'span',title.length>48?title.slice(0,46)+'…':title)
  if(!person&&caption&&title.length<36)make(b,'small',caption.length>42?caption.slice(0,40)+'…':caption)
  b.onfocus=()=>{if(b.matches(':focus-visible')){x=stage.clientWidth/2-cx*s;y=stage.clientHeight/2-cy*s;transform()}}
 }
 const evidence=$('route-evidence'),note=i>=0?D.routes[routes[i]].evidence:null;
 evidence.replaceChildren();evidence.hidden=!note;
 if(note){evidence.append(document.createTextNode(note.description+' '));link(evidence,note.label,evidence.dataset.prefix+note.page)}
 fit();detail(pts[id]?id:center);
 $('tip').textContent=Object.keys(pts).length+' records · '+edges.length+' visible connections · '+(lens==='all'?'All relationship types':(META.relation_groups[lens]?.label||META.relation_types[lens]||lens))+'. Drag to move. Use + to zoom. Select a record for the source and other connections.'
}
views.onchange=()=>{localPage=0;detailPage=0;render(routes.indexOf(views.value),chosen)};
cats.onchange=()=>{let group=cats.value;setupViews(group);localPage=0;detailPage=0;if(views.value!=='local')render(routes.indexOf(views.value),chosen);else render(-1,chosen)};
lenses.onchange=()=>{lens=lenses.value;localPage=0;detailPage=0;render(idx,center,chosen)};
function go(name){lens='all';lenses.value=lens;localPage=0;detailPage=0;setCategory(META.groups[name]||'all',name);render(routes.indexOf(name),chosen)}
$('ring').onclick=()=>go('State ring');$('gov').onclick=()=>go('Governors');
$('gov-home').onclick=()=>go('Government review - overview');$('llc-compare').onclick=()=>go('Government review - LLC comparison');$('pac-home').onclick=()=>go(routes.find(k=>k.startsWith('Government review - CoreCivic PAC identity'))||'Government review - overview');
let results=$('matches');
field.oninput=()=>{let v=field.value.trim().toLowerCase();results.replaceChildren();if(!v)return;
 let a=D.cards.filter(c=>[c.id,c.name,c.notes,c.caption].join(' ').toLowerCase().includes(v)).sort((a,b)=>Number(b.name.toLowerCase().includes(v))-Number(a.name.toLowerCase().includes(v)));if(a.length>80)make(results,'div','Showing 80 of '+a.length+' matches. Refine your search by name, office or record ID.','empty');a=a.slice(0,80);
 for(let c of a){let b=action(results,c.name,()=>{results.replaceChildren();field.value='';localPage=0;detailPage=0;render(-1,c.id)},'item');b.type='button';make(b,'small',c.kind+' · '+c.caption)}
 if(!a.length)make(results,'div','No matching record. Try fewer words.','empty')};
$('search').onsubmit=e=>{e.preventDefault();results.querySelector('button')?.click()};field.onkeydown=e=>{if(e.key==='Escape')results.replaceChildren()};document.addEventListener('click',e=>{if(!e.target.closest('form'))results.replaceChildren()})
$('share').onclick=async()=>{let url=location.href;try{await navigator.clipboard.writeText(url);$('share').textContent='Copied';setTimeout(()=>$('share').textContent='Copy link',1800)}catch{prompt('Copy view link',url)}}
function renderLocationHash(){
 const params=new URLSearchParams(location.hash.slice(1));
 const index=routes.indexOf(params.get('view'));
 const local=params.get('view')==='local'&&C.has(params.get('center'));
 lens=[...lenses.options].some(o=>o.value===params.get('lens'))?params.get('lens'):'all';lenses.value=lens;
 localPage=Math.max(0,Number.parseInt(params.get('localPage')||'0',10)||0);
 const chosenIndex=index<0&&!local?Math.max(0,routes.indexOf(META.default_view)):index;
 if(chosenIndex>=0)setCategory(META.groups[routes[chosenIndex]]||'all',routes[chosenIndex]);else setCategory('all','local');
 render(chosenIndex,params.get('center'),params.get('id'));
}
const downloadRequested=location.hash==='#download';
renderLocationHash();
window.addEventListener('hashchange',()=>{
 if(location.hash==='#download'){$('download').scrollIntoView();return}
 renderLocationHash();
});
let narrow=stage.clientWidth<620;
new ResizeObserver(()=>{if(narrow!==(stage.clientWidth<620)){narrow=!narrow;render(idx,center,chosen)}else fit()}).observe(stage);
if(downloadRequested)$('download').scrollIntoView()

