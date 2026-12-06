"use strict";
const d=window.RECORDS, el=id=>document.getElementById(id), q=el('q'),sel=el('set'),list=el('results');
const all=d.cards.concat(d.ledger),sets={all,cards:d.cards,ledger:d.ledger,florida:d.florida};
const byId=new Map(all.map(r=>[r.id,r])), clean=s=>s.toLowerCase().normalize("NFKD").replace(/[$,\u0300-\u036f]/g,'');
const stateNames={LA:"Louisiana",TX:"Texas",AR:"Arkansas",AZ:"Arizona",GA:"Georgia",AL:"Alabama",TN:"Tennessee",FL:"Florida"};
const key=r=>clean([r.id,r.name,r.notes,r.caption,r.kind,r.account,r.period,r.basis,r.detail,r.usd,r.state,stateNames[r.state],r.locator,r.sources?.map(x=>x.title).join(' ')].join(" "));
const terms=new Map(all.map(r=>[r.id,key(r)])),fmt=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"});
function node(p,tag,text){let x=document.createElement(tag);if(text!=null)x.textContent=text;p.append(x);return x}
function source(p,s){
 const row=node(p,'li'),title=s.title || 'Open public register';
 if(/^https?:\/\//i.test(s.url)||s.local){
  const a=node(row,'a',title+(s.local?' · excerpt':''));a.href=window.mapSourceTarget(s);a.rel='noreferrer';a.target='_blank';
 }else node(row,'b',title);
 if(s.locator)node(row,'div',s.locator)
}
const root=location.href.split('#')[0],make=id=>root+'#record='+encodeURIComponent(id)
async function copy(u,b){
 try{await navigator.clipboard.writeText(u);const old=b.innerText;b.innerText='Copied';setTimeout(()=>b.innerText=old,1400)}
 catch(e){prompt("Copy this address",u)}
}
function result(r,open=false){
 const box=node(list,'details');box.className='result';
 const card=r.sources!==undefined;
 let line=node(box,'summary',card?r.name:fmt.format(+r.usd)+' · '+r.name)
 node(line,'small',card?[r.kind,r.caption].filter(Boolean).join(' · '):[r.state,r.period,r.basis,r.detail].join(' · '));
 function detail(){
  node(box,'p',card?r.notes:r.account)
  let ss=card?r.sources:[r];
  if(ss.length){let ul=node(box,'ul');ss.forEach(z=>source(ul,z))}
  else node(box,'p','See related records below for evidence.')
  if(card){
   const edges=d.edges.filter(a=>a.from===r.id||a.to===r.id)
   if(edges.length){
    const sub=node(box,'details');node(sub,'summary','Related records · '+edges.length);
    node(sub,'p','Each label describes a connection. A connection alone does not show money changing hands.')
    let ul=node(sub,'ul')
    for(let a of edges){let dest=byId.get(a.from===r.id?a.to:a.from);if(!dest)continue;
      let li=node(ul,'li'),link=node(li,'a',dest.name);link.href=make(dest.id);
      node(li,'div',(byId.get(a.from)?.name||'')+' · '+(a.label||'related')+' · '+(byId.get(a.to)?.name||''));if(a.notes)node(li,'div',a.notes);node(li,'a','Review this relationship').href='relationships.html#edge='+encodeURIComponent(a.id)
      if(a.sources?.length){let ul2=node(li,'ul');a.sources.forEach(v=>source(ul2,v))}
    }
   }
  }
  const tools=node(box,'p'),a=node(tools,'a','Link to this record');a.href=make(r.id);const btn=node(tools,'button','Copy link');btn.className='link';btn.onclick=()=>copy(a.href,btn)
  if(card)node(tools,'a','View on map').href='map.html#'+new URLSearchParams({view:'local',center:r.id,id:r.id})
 }
 if(open){detail();box.open=true}else box.addEventListener('toggle',detail,{once:true})
}
let matches=[],n=0,limit=16;
function next(){
 matches.slice(n,n+limit).forEach(r=>result(r));n=Math.min(n+limit,matches.length);el('more').hidden=n===matches.length;
 el('count').textContent=n+' of '+matches.length.toLocaleString('en-US')+' matches'
}
function reset(){list.replaceChildren();el('more').hidden=true;el('share').hidden=false;n=0}
const searchURL=()=>root+'#'+new URLSearchParams({set:sel.value,q:q.value.trim()})
function search(change=true){
 reset();if(change)history.replaceState(null,'',searchURL())
 const text=clean(q.value.trim()),words=text.split(/\s+/);
 if(!text&&sel.value==='all'){el('count').textContent=d.cards.length.toLocaleString('en-US')+' findings and '+d.ledger.length.toLocaleString('en-US')+' financial entries';return}
 matches=sets[sel.value].filter(r=>words.every(w=>terms.get(r.id).includes(w)))
 if(text){const rank=r=>(r.usd===text?5:0)+(clean(r.name).includes(text)?2:0)+(r.sources?1:0);matches.sort((a,b)=>rank(b)-rank(a))}
 next();if(!matches.length)node(list,'p','Try fewer words or switch to All records. Some vendors appear under shortened names.')
}
function read(){if(location.hash==='#notes'){el('notes').parentElement.open=true;el('notes').scrollIntoView();return}
 const params=new URLSearchParams(location.hash.slice(1)),id=params.get('record')
 if(id){reset();q.value='';sel.value='all';el('share').hidden=true;el('count').textContent='Selected record · '+id.slice(0,50);let r=byId.get(id);r?result(r,true):node(list,'p','Record not found. Try a search.')}
 else if(params.has('set')){sel.value=Object.hasOwn(sets,params.get('set'))?params.get('set'):'all';q.value=(params.get('q')||'').slice(0,180);search(false)}
 else return
 el('records').scrollIntoView();
}
sel.onchange=()=>search();q.oninput=()=>search();document.querySelector('form').onsubmit=e=>{e.preventDefault();search()}
document.querySelectorAll('[data-q]').forEach(b=>b.onclick=()=>{sel.value='all';q.value=b.dataset.q;search()})
el('clear').onclick=()=>{q.value='';sel.value='all';search();q.focus()}
el('more').onclick=next;el('share').onclick=e=>copy(searchURL(),e.target)
d.notes.forEach(x=>node(el('notes'),'p',x))
window.onhashchange=read;search(false);read()

