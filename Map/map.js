"use strict";
const $=id=>document.getElementById(id),D=window.RECORDS,P=window.PORTRAITS,C=new Map(D.cards.map(c=>[c.id,c])),E=new Map(D.edges.map(e=>[e.id,e]));
const net=$('net'),stage=$('stage'),info=$('info'),views=$('view'),field=$('search').querySelector('input');
const routes=Object.keys(D.routes),other=(e,id)=>e.from===id?e.to:e.from,related=id=>D.edges.filter(e=>e.from===id||e.to===id);
function make(p,t,s,cls){let a=document.createElement(t);if(cls)a.className=cls;if(s!=null)a.textContent=s;p.append(a);return a}
function link(p,t,u){if(!u)return make(p,'span',t);let a=make(p,'a',t);a.href=u;a.rel='noreferrer';return a}
function action(p,t,f,cls){let b=make(p,'button',t,cls);b.onclick=f;return b}
function photo(p,id){let a=P[id];if(!a?.img)return;let i=make(p,'img');i.alt='';i.src=a.img;i.style.borderColor=({Republican:'#c44b4a',Democratic:'#3172c3'})[a.party]||'#839798'}
for(let [id,x] of Object.entries(P))if(x.img)link(make($('credits'),'li'),C.get(id).name+' · '+x.credit,x.url);
routes.forEach(k=>make(views,'option',k).value=k);make(views,'option','Selected record and neighbors').value='local';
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
 chosen=id;let c=C.get(id),a=P[id];info.replaceChildren();
 make(info,'small',c.kind+(a?.party?' · '+a.party:''));make(info,'h2',c.name);
 if(a?.img){photo(info,id);make(info,'br');link(make(info,'small'),a.credit,a.url)}
 if(c.caption)make(info,'b',c.caption);make(info,'p',c.notes)
 let line=make(info,'div',null,'line');action(line,'Center on this',()=>render(-1,id),'link');
 link(line,'Record', 'records-search.html#record='+encodeURIComponent(id));link(line,'Search payments','records-search.html#set=ledger&q='+encodeURIComponent(c.name.split(' (')[0]));
 if(c.sources.length){let dd=make(info,'details');make(dd,'summary','Documents · '+c.sources.length);sources(dd,c.sources);dd.open=c.sources.length<=3}
 let ties=related(id);make(info,'h3','Connections · '+ties.length)
 for(let e of ties.sort((a,b)=>Number(edges.includes(b))-Number(edges.includes(a)))){
  let dest=other(e,id),b=action(info,C.get(dest).name,()=>{if(pts[dest]&&idx!==-1)select(dest);else render(-1,dest)},'item');
  make(b,'small',e.label||'Related record')
  link(info,'Review this relationship · '+(e.sources.length?'citation attached':'no citation attached'),'relationships.html#edge='+encodeURIComponent(e.id));
  if(e.sources?.length||e.notes){let dd=make(info,'details');make(dd,'summary','Evidence for this link');if(e.notes)make(dd,'p',e.notes);sources(dd,e.sources)}
 }
 info.scrollTop=0;
 for(let b of net.querySelectorAll('button')){let on=b.dataset.id===id;b.classList.toggle('current',on);b.setAttribute('aria-pressed',String(on))}
 for(let path of net.querySelectorAll('line')){let e=E.get(path.dataset.id);if(!e.sources.length){path.setAttribute('stroke-dasharray','3 7');path.setAttribute('opacity','.55')}path.setAttribute('stroke',e.id==='gov26-ust-campaign-link'?'#e16d65':([e.from,e.to].includes(id)?'#ffd574':'#78acb4'));if(e.id.startsWith('gov26-')&&e.id!=='gov26-ust-campaign-link')path.setAttribute('stroke-dasharray','8 6');if(e.id.startsWith('mechanism-')&&!e.end){path.setAttribute('stroke-dasharray','5 7');path.setAttribute('stroke','#a8a8a8')}if(e.id.startsWith('ev3-gap-')){path.setAttribute('stroke-dasharray','5 7');path.setAttribute('stroke','#d59c61')}}
 const hash=new URLSearchParams({view:idx<0?'local':routes[idx],id,center});history.replaceState(null,'','#'+hash)
}
function select(id){detail(id);if(innerWidth<=900)info.scrollIntoView({block:'start'})}
function render(i,anchor,id){
 idx=i;views.value=i<0?'local':routes[i];net.replaceChildren();
 if(i>=0){let r=D.routes[routes[i]];pts=r.points;edges=r.links.map(v=>E.get(v));center=Object.keys(pts)[0]}
 else{
 center=anchor;edges=related(center);pts={[center]:[0,0,'Selected record']};let ids=[...new Set(edges.map(e=>other(e,center)))].filter(k=>k!==center)
 ids.forEach((k,j)=>{let a=j/ids.length*Math.PI*2,b=Math.max(1,ids.length/7);pts[k]=[b*350*Math.cos(a),b*186*Math.sin(a),edges.find(e=>other(e,center)===k).label]})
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
 $('tip').textContent=Object.keys(pts).length+' records · '+edges.length+' connections. Drag to move. Use + to zoom. Select a record for the source and other connections.'
}
views.onchange=()=>render(routes.indexOf(views.value),chosen);
$('ring').onclick=()=>render(0);$('gov').onclick=()=>render(routes.indexOf('Governors'));
let results=$('matches');
field.oninput=()=>{let v=field.value.trim().toLowerCase();results.replaceChildren();if(!v)return;
 let a=D.cards.filter(c=>[c.name,c.notes,c.caption].join(' ').toLowerCase().includes(v)).sort((a,b)=>Number(b.name.toLowerCase().includes(v))-Number(a.name.toLowerCase().includes(v)));
 for(let c of a){let b=action(results,c.name,()=>{results.replaceChildren();field.value='';render(-1,c.id)},'item');b.type='button';make(b,'small',c.kind+' · '+c.caption)}
 if(!a.length)make(results,'div','No matching record. Try fewer words.','empty')};
$('search').onsubmit=e=>{e.preventDefault();results.querySelector('button')?.click()};field.onkeydown=e=>{if(e.key==='Escape')results.replaceChildren()};document.addEventListener('click',e=>{if(!e.target.closest('form'))results.replaceChildren()})
$('share').onclick=async()=>{let url=location.href;try{await navigator.clipboard.writeText(url);$('share').textContent='Copied';setTimeout(()=>$('share').textContent='Copy link',1800)}catch{prompt('Copy view link',url)}}
function renderLocationHash(){
 const params=new URLSearchParams(location.hash.slice(1));
 const index=routes.indexOf(params.get('view'));
 const local=params.get('view')==='local'&&C.has(params.get('center'));
 render(index<0&&!local?0:index,params.get('center'),params.get('id'));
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

