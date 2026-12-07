/* Game of Loans RPG runtime — state, input, interactions, quests and save format. */
(function(){
"use strict";
const D=window.GOL_DATA,G=window.GOL_WORLD,$=s=>document.getElementById(s);
const SAVE="game-of-loans.walkable.v6";
const ROLES=window.GOL_ROLES;
const world=new G.World($("world"),$("mini"));
const copy=x=>JSON.parse(JSON.stringify(x));
const esc=s=>String(s??"").replace(/[&<>"']/g,k=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[k]);
const L=(a,b)=>state.locale==="es"?b:a;
const T=o=>typeof o==="string"?o:o?.[state.locale]??"";
const defaultState=()=>({format:SAVE,version:6,pendingPromotion:null,pendingGrowth:null,presidencyStep:0,legacyCommerce:null,layoutRevision:2,legislation:{pushed:[],signed:[],order:false},jail:{started:false,reviewed:[],released:[],turns:[],countSeen:false,mealReviewed:false,imported:false,returned:false,mealMemo:false,paroleRefused:false,paroleCycles:0,releaseWalk:null,returnScene:false,pendingIntake:null,auditWarnings:0,auditDodged:false,legacy:false,auditChoice:null,auditFeePosted:false,extras:[],suspects:[],matSeen:false,suspectSeq:0},character:{gender:"male",race:"white"},locale:"en",area:"town",x:D.world.start.x,y:D.world.start.y,rank:0,llcs:0,completed:{},facing:1,moving:false,sound:true,exchangeAttempt:false,exchangeDemoSeen:false,coins:3,exchanges:0,interactions:{}});
let state=defaultState(),started=false,points=[],queued=null,pressed=new Set(),modal=null,toastTimer=0,last=performance.now(),saveTime=0,lastHint="",audio=null;
function currentOffice(){return state.completed.president?null:D.offices[state.rank]||null;}
function activeId(){
 const o=currentOffice();if(!o)return "";
 if(state.rank===1){
   const remaining=D.jail.residents.find(n=>!state.jail.reviewed.includes(n.id));
   if(state.jail.imported&&state.jail.released.length&&!state.jail.paroleRefused)return state.area==="town"?(state.jail.releaseWalk?.area==="sheriff"?"sheriff":D.jail.paroleId):"exit";
   const objective=!state.jail.started||!remaining?"sheriff":remaining.id;
   if(state.area==="town")return objective;
   return state.area==="sheriff"&&(!state.jail.started||!remaining)?"case":"exit";
 }
 if(state.rank===2&&state.jail.started)return state.area==="town"?"sheriff":state.area==="sheriff"?"case":"exit";
 if(state.area==="town"&&state.rank===0&&!state.exchangeAttempt)return "councillor";
 return state.area==="town"?o.id:state.area===o.id?"case":"exit";
}
function readSave(raw){
 if(!raw||!((raw.format===SAVE&&raw.version===6)||(raw.format==="game-of-loans.walkable.v5"&&raw.version===5)||(raw.format==="game-of-loans.walkable.v4"&&raw.version===4)||(raw.format==="game-of-loans.walkable.v3"&&raw.version===3)||(raw.format==="game-of-loans.walkable.v2"&&raw.version===2)||(raw.format==="game-of-loans.walkable.v1"&&raw.version===1)))throw Error("Unsupported save");
 let s=defaultState();s.locale=raw.locale==="es"?"es":"en";s.sound=raw.sound!==false;
 if(raw.completed&&typeof raw.completed==="object"){
  for(const o of D.offices){const r=raw.completed[o.id];if(!r||typeof r.choice!=="string")break;
    s.completed[o.id]={choice:r.choice.slice(0,40),at:typeof r.at==="string"?r.at.slice(0,40):""};s.rank++;s.llcs=o.next;
  }
 }
 s.rank=Math.min(D.offices.length-1,s.rank);
 if(s.completed.president){if([32,700,800].includes(raw.llcs))s.llcs=raw.llcs;const old=raw.completed?.commerce||raw.legacyCommerce;if(old&&typeof old.choice==="string")s.legacyCommerce={choice:old.choice.slice(0,40),at:typeof old.at==="string"?old.at.slice(0,40):""};}
 s.presidencyStep=s.rank===6?Math.max(0,Math.min(2,Number.isInteger(raw.presidencyStep)?raw.presidencyStep:0)):0;
 s.area=raw.area==="commerce"&&s.completed.president?"president":raw.area==="town"||D.offices.some(o=>o.id===raw.area&&o.rank<=s.rank)?raw.area:"town";
 if(raw.area!=="commerce"&&!(s.area==="sheriff"&&raw.layoutRevision!==2)&&Number.isFinite(raw.x)&&Number.isFinite(raw.y)&&G.passable(s.area,raw.x,raw.y)){s.x=raw.x;s.y=raw.y;}
 else{const p=s.area==="town"?D.world.start:G.dims(s.area).spawn;s.x=p.x;s.y=p.y}
 s.facing=raw.facing===-1?-1:1;
 s.exchangeAttempt=!!raw.exchangeAttempt||s.rank>0;
 s.exchangeDemoSeen=!!raw.exchangeDemoSeen||s.rank>1;
 s.coins=Number.isInteger(raw.coins)&&raw.coins>=0&&raw.coins<=100000?raw.coins:3;
 s.exchanges=Number.isInteger(raw.exchanges)&&raw.exchanges>=0&&raw.exchanges<=100?raw.exchanges:0;
 for(const n of D.extras)if(raw.interactions?.[n.id]===true)s.interactions[n.id]=true;
 if(s.rank===0&&s.area==="council"&&["sheriff-intro","sheriff-badge"].includes(raw.pendingPromotion))s.pendingPromotion=raw.pendingPromotion;
 if(s.rank>=1&&raw.jail?.started===true){
   const allowed=D.jail.residents.map(n=>n.id);
   s.jail.started=true;
   s.jail.reviewed=[...new Set(Array.isArray(raw.jail.reviewed)?raw.jail.reviewed.filter(id=>allowed.includes(id)):[])];
   s.jail.released=Array.isArray(raw.jail.released)&&raw.jail.released.includes(D.jail.paroleId)&&s.jail.reviewed.includes(D.jail.paroleId)?[D.jail.paroleId]:[];
   s.jail.imported=raw.jail.imported===true&&s.jail.reviewed.length===D.jail.residents.length;
   s.jail.returned=s.jail.imported&&raw.jail.returned===true&&!s.jail.released.length;
   s.jail.returnScene=s.rank===1&&s.jail.imported&&s.jail.released.length===1&&raw.jail.returnScene===true;
   s.jail.pendingIntake=s.rank===1&&s.jail.reviewed.includes(raw.jail.pendingIntake)&&!s.jail.imported?raw.jail.pendingIntake:null;
   s.jail.mealMemo=raw.jail.mealMemo===true;
   s.jail.paroleRefused=raw.jail.paroleRefused===true||s.rank>=2||raw.pendingPromotion==="auditor";
   s.jail.paroleCycles=Math.max(0,Math.min(1000,Number.isInteger(raw.jail.paroleCycles)?raw.jail.paroleCycles:(s.jail.returned||s.jail.released.length?1:0)));
   s.jail.auditWarnings=Math.max(0,Math.min(2,Number(raw.jail.auditWarnings)||0));
   s.jail.auditDodged=raw.jail.auditDodged===true&&s.jail.auditWarnings===2;
   const rw=raw.jail.releaseWalk;
   if(s.jail.released.length&&rw&&["town","sheriff"].includes(rw.area)&&raw.layoutRevision===2&&Number.isFinite(rw.x)&&Number.isFinite(rw.y)&&G.passable(rw.area,rw.x,rw.y))s.jail.releaseWalk={area:rw.area,x:rw.x,y:rw.y,done:!!rw.done,facing:rw.facing===-1?-1:1};
   else if(s.jail.released.length&&s.jail.imported){const n=D.jail.residents.find(r=>r.id===D.jail.paroleId);s.jail.releaseWalk={area:"town",x:n.x,y:n.y,done:true,facing:1};}
   s.jail.legacy=raw.jail.legacy===true||(!s.jail.imported&&(s.rank>=2||s.jail.released.length>0));
   s.jail.countSeen=!!raw.jail.countSeen||s.jail.released.length>0||s.rank>1;
   s.jail.mealReviewed=raw.jail.mealReviewed===true||s.rank>=2||raw.pendingPromotion==="auditor";
   const sid=v=>typeof v==="string"&&/^suspect-\d{1,4}$/.test(v)?Number(v.slice(8)):-1;
   s.jail.extras=s.jail.imported?(Array.isArray(raw.jail.extras)?raw.jail.extras:[]).map(n=>sid(n?.id)).filter(k=>k>=0).filter((k,i,a)=>a.indexOf(k)===i).slice(0,400).map(k=>G.suspectProfile(k)):[];
   s.jail.suspects=s.rank===1&&s.jail.imported?(Array.isArray(raw.jail.suspects)?raw.jail.suspects:[]).filter(q=>q&&sid(q.id)>=0&&Number.isFinite(q.x)&&Number.isFinite(q.y)&&G.passable("town",q.x,q.y)&&!s.jail.extras.some(e=>e.id===q.id)).slice(0,2).map(q=>({...G.suspectProfile(sid(q.id)),x:q.x,y:q.y})):[];
   s.jail.matSeen=raw.jail.matSeen===true;
   s.jail.suspectSeq=Math.max(Number.isInteger(raw.jail.suspectSeq)&&raw.jail.suspectSeq>=0?Math.min(raw.jail.suspectSeq,9999):0,...[...s.jail.extras,...s.jail.suspects].map(n=>sid(n.id)+1),0);
   const seen=new Set();
   s.jail.turns=(Array.isArray(raw.jail.turns)?raw.jail.turns:[]).filter(t=>t&&typeof t.id==="string"&&!seen.has(t.id)&&seen.add(t.id)&&Number.isInteger(t.beds)&&t.beds>=0&&t.beds<=s.jail.reviewed.length+(s.jail.imported?D.jail.transferRoster.length:0)+s.jail.extras.length&&(/^(case:resident-|office:|parole:release$|transfer:contract$)/).test(t.id)).slice(0,32).map(t=>({id:t.id.slice(0,64),beds:t.beds}));
   s.jail.auditChoice=["there","buddy","independent","pass","warn"].includes(raw.jail.auditChoice)?raw.jail.auditChoice:null;
   s.jail.auditFeePosted=s.rank>=2&&!!s.jail.auditChoice&&raw.jail.auditFeePosted===true;
 }
 if(s.rank===1&&s.area==="sheriff"&&s.jail.reviewed.length===D.jail.residents.length&&raw.pendingPromotion==="auditor")s.pendingPromotion="auditor";
 const bills=["sb10","hb9","hb10"];
 s.legislation.pushed=bills.filter(id=>s.rank>=4||raw.legislation?.pushed?.includes(id));
 s.legislation.signed=bills.filter(id=>s.rank>=5||raw.legislation?.signed?.includes(id));
 s.legislation.order=s.rank>=5||raw.legislation?.order===true;
 if((s.rank===2&&raw.pendingPromotion==="senator")||(s.rank===3&&raw.pendingPromotion==="governor"))s.pendingPromotion=raw.pendingPromotion;
 if(!s.completed.president&&s.rank>0&&raw.pendingGrowth?.rank===s.rank){const g=raw.pendingGrowth;s.pendingGrowth={rank:s.rank,beforeCompanies:D.offices[s.rank-1].rank===0?0:D.offices[s.rank-2].next,beforeReceipts:Math.max(0,Number.isFinite(g.beforeReceipts)?g.beforeReceipts:0)};}
 return s;
}
function loadLocal(){try{let v=localStorage.getItem(SAVE)||localStorage.getItem("game-of-loans.walkable.v5")||localStorage.getItem("game-of-loans.walkable.v4")||localStorage.getItem("game-of-loans.walkable.v3")||localStorage.getItem("game-of-loans.walkable.v2")||localStorage.getItem("game-of-loans.walkable.v1");return v?readSave(JSON.parse(v)):null;}catch(e){return null}}
const old=loadLocal();if(old)state.locale=old.locale;
function save(){
 if(!started)return;
 try{let s=copy(state);s.moving=false;localStorage.setItem(SAVE,JSON.stringify(s));}catch(e){}
}
let voiceAudio=null,voiceToken=0,sirenAudio=null;
function stopVoice(){
 voiceToken++;
 if(voiceAudio){voiceAudio.pause();voiceAudio.currentTime=0;voiceAudio=null;}
 try{window.speechSynthesis?.cancel()}catch{}
}
function stopSiren(){if(sirenAudio){sirenAudio.pause();sirenAudio.currentTime=0;}}
function voicePlan(m){
 if(!m)return [];
 switch(m.kind){
 case "promotion":return [m.stage==="sheriff-intro"?"sheriff-intro":"sheriff-badge"];
 case "auditor-promotion":return [jailTotals().people>=100&&state.jail.paroleRefused?"full-jail-audit":"audit-offer"];
 case "office-promotion":return [m.office==="senator"?"senator-offer":"governor-offer"];
 case "jail-desk":return !state.jail.started?["jail-empty"]:[];
 case "intake-escort":return ["arrest-"+(D.jail.residents.findIndex(n=>n.id===m.id)+1)];
 case "transfer":return [m.stage==="offer"?"transfer-offer":"transfer-full"];
 case "suspect":return ["arrest-"+(1+(Number(String(m.id).slice(8))||0)%4)];
 case "meal-review":return ["food"];
 case "parole":return [m.stage==="walking"?"parole-empty":state.jail.paroleCycles?"parole-again":"parole-first"];
 case "return-case":return ["elias","beds"];
 case "self-audit":return ["audit-question"];
 case "audit":return [];
 case "growth":return [state.rank===3?"senate-risk":"power-"+state.rank];
 case "legislation":{const q=state.rank===3?state.legislation.pushed:state.legislation.signed;const r=legislativeRecords.find(r=>!q.includes(r.id));return r?(state.rank===3?["bill-"+r.id]:[]):!state.legislation.order?["executive-order"]:[];}
 case "presidency":return m.step===0?["presidency"]:[];
 case "case":return m.id==="senate"?["federal-senate"]:[];
 default:return [];
 }
}
function playVoice(keys){
 stopVoice();stopSiren();const seq=keys.filter(k=>D.voices[k]),token=voiceToken;
 if(!state.sound||document.hidden||!seq.length)return;
 const next=()=>{
  if(token!==voiceToken||!state.sound||document.hidden||!seq.length)return;
  const key=seq.shift(),rec=D.voices[key];
  if(state.locale==="es"){
   try{
    const vv=window.speechSynthesis?.getVoices().filter(v=>/^es(?:-|_)/i.test(v.lang))||[];
    if(!vv.length){if($("voice-status"))$("voice-status").textContent=L("Captions available","Subtítulos disponibles · voz española no instalada");return;}
    const u=new SpeechSynthesisUtterance(rec.es);u.lang="es-MX";u.voice=vv[0];u.rate=1;u.onend=next;u.onerror=next;speechSynthesis.speak(u);
   }catch{}
  }else{
   try{
    const a=new Audio("assets/voices/"+key+".wav");voiceAudio=a;a.volume=.86;a.onended=next;a.onerror=()=>{if(token===voiceToken&&$("voice-status"))$("voice-status").textContent=L("Audio unavailable · captions on","Audio no disponible · subtítulos");};
    a.play().catch(()=>{if(token===voiceToken&&$("voice-status"))$("voice-status").textContent=L("Press Replay voice to listen","Pulsa Repetir voz para escuchar");});
   }catch{}
  }
 };
 if($("voice-status"))$("voice-status").textContent=L("Voiceover","Narración");
 next();
}
function attachVoice(m){
 stopVoice();stopSiren();const keys=voicePlan(m).filter(k=>D.voices[k]);if(!keys.length)return;
 const host=$("panel").querySelector(".body,.promotion-invite,.promotion-reveal");if(!host)return;
 const line=document.createElement("div");line.className="voice-line";line.dataset.voiceKeys=keys.join(",");
 const label=document.createElement("span");label.className="voice-caption";label.textContent=keys.map(k=>D.voices[k][state.locale]).join(" ");
 const tools=document.createElement("div");tools.className="voice-tools";
 const btn=document.createElement("button");btn.type="button";btn.dataset.action="voice-replay";btn.className="voice-replay";btn.textContent=L("Replay voice","Repetir voz");
 const info=document.createElement("small");info.id="voice-status";info.textContent=state.sound?L("Voiceover","Narración"):L("Sound off · captions on","Sin sonido · subtítulos");
 tools.append(btn,info);line.append(label,tools);const h=host.querySelector("h2");if(h)h.after(line);else host.appendChild(line);
 if(state.sound)playVoice(keys);
}
function updateSiren(){
 const on=started&&state.sound&&!document.hidden&&!modal&&!sceneLocked()&&state.rank===1&&state.area==="town"&&state.jail.started&&state.moving;
 if(!on){if(sirenAudio&&!sirenAudio.paused)stopSiren();return;}
 if(!sirenAudio){sirenAudio=new Audio("assets/voices/siren.wav");sirenAudio.loop=true;sirenAudio.volume=.27;}
 if(sirenAudio.paused&&!sirenAudio._trying){sirenAudio._trying=true;sirenAudio.play().catch(()=>{}).finally(()=>{sirenAudio._trying=false;});}
}
function sound(kind="tap"){
 if(!state.sound)return;
 try{
  audio=audio||new (window.AudioContext||window.webkitAudioContext)();
  if(audio.state==="suspended")audio.resume().catch(()=>{});
  const seq=kind==="level"?[392,523,659,784]:kind==="dodge"?[220,175]:[520],now=audio.currentTime;
  for(let i=0;i<seq.length;i++){
   const o=audio.createOscillator(),g=audio.createGain();o.type=kind==="dodge"?"triangle":"sine";o.frequency.value=seq[i];
   const t=now+i*.105;g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.045,t+.014);g.gain.exponentialRampToValueAtTime(.0001,t+.18);o.connect(g);g.connect(audio.destination);o.start(t);o.stop(t+.19);
  }
 }catch(e){}
}
function toast(s){
 $("toast").textContent=s;$("toast").hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$("toast").hidden=true,3200)
}
function stop(){points=[];queued=null;pressed.clear();state.moving=false}
function begin(s){
 $("creator").hidden=true;
 state=s;releaseRoute=[];releaseKey="";started=true;stop();closeModal();$("start").hidden=true;world.resetCamera(state,state.area);refresh();save();$("world").focus();
 if(resumeRequiredScene()){}
 else if(state.rank===1&&state.area==="sheriff"&&state.jail.released.length&&state.jail.imported){if(state.jail.releaseWalk?.area==="town")exitToTown();else paroleDialog("walking");}
 else if(state.rank===0&&state.area==="town"&&!state.exchangeAttempt){toast(D.voices.opening[state.locale]);playVoice(["opening"]);}
}
function jailOccupants(){
 return state.jail.reviewed.filter(id=>!state.jail.released.includes(id));
}
function jailTotals(){
 const people=jailOccupants().length+(state.jail.imported?D.jail.transferRoster.length:0)+(state.jail.extras||[]).length;
 const bedDays=state.jail.turns.reduce((n,t)=>n+t.beds,0);
 const services=bedDays*D.jail.serviceReceipt,audit=state.jail.auditFeePosted?D.jail.auditFee:0;
 return {people,days:state.jail.turns.length,bedDays,gross:bedDays*D.jail.dailyReceipt,services,audit,company:services+audit,perDay:people*D.jail.dailyReceipt};
}
function postJailDay(id){
 if(!state.jail.started||state.jail.turns.some(t=>t.id===id))return;
 state.jail.turns.push({id,beds:jailTotals().people});
}
let incomeMeter=null,incomeVisual=0,incomeTarget=0,incomeReady=false;
function refreshIncome(j){
 if(!incomeMeter){
   incomeMeter=document.createElement("aside");incomeMeter.id="income-meter";incomeMeter.className="income-meter";incomeMeter.hidden=true;
   incomeMeter.setAttribute("aria-label","Game accounts");
   incomeMeter.innerHTML='<div class="income-kicker" id="income-heading"></div><div class="income-main"><span id="income-total">0</span><small id="income-units"></small></div><div class="income-track"><i id="income-fill"></i></div><div class="income-row"><span id="income-rate-label"></span><b id="income-rate">0</b></div><div class="income-row"><span id="income-beds-label"></span><b id="income-beds">0 / 4</b></div><div class="income-divider"></div><div class="income-row"><span id="income-service-label"></span><b id="income-services">0</b></div><div class="income-row" id="income-audit-row"><span id="income-audit-label"></span><b id="income-audit">0</b></div><div class="income-row income-company"><span id="income-company-label"></span><b id="income-company">0</b></div><div class="income-note" id="income-note"></div>';
   $("game").appendChild(incomeMeter);
 }
 const show=started&&state.rank>=1&&state.jail.started;
 incomeMeter.hidden=!show;
 $("game").classList.toggle("has-income",show);
 if(!show){incomeReady=false;return}
 const old=incomeTarget;incomeTarget=j.gross;
 if(!incomeReady||incomeVisual>incomeTarget||matchMedia("(prefers-reduced-motion: reduce)").matches){incomeVisual=incomeTarget;incomeReady=true;}
 $("income-heading").textContent=L("INCOME METER","INDICADOR DE INGRESOS");
 $("income-total").dataset.target=String(j.gross);
 $("income-units").textContent=L("facility receipts","ingresos de cárcel");
 $("income-rate-label").textContent=L("Next story day","Próximo día");
 $("income-rate").textContent="+"+j.perDay;
 $("income-beds-label").textContent=j.people>D.jail.capacity?L("People held","Personas retenidas"):L("Occupied beds","Plazas ocupadas");$("income-beds").classList.toggle("over",j.people>D.jail.capacity);
 $("income-beds").textContent=j.people+" / "+D.jail.capacity;
 $("income-service-label").textContent=L("Service receipts","Ingresos de servicios");
 $("income-services").textContent=j.services;
 $("income-audit-label").textContent=L("Audit / consultation","Auditoría / asesoría");
 $("income-audit").textContent=j.audit;
 $("income-audit-row").hidden=!j.audit;
 $("income-company-label").textContent=L("Company receipts","Ingresos de empresa");
 $("income-company").textContent=j.company;
 $("income-note").textContent=L("Game units · day ","Unidades del juego · día ")+j.days;
 if(incomeTarget>old&&old>0){incomeMeter.classList.remove("receipt-posted");void incomeMeter.offsetWidth;incomeMeter.classList.add("receipt-posted")}
 paintIncome(0);
}
function paintIncome(dt){
 if(!incomeMeter||incomeMeter.hidden)return;
 if(incomeVisual<incomeTarget)incomeVisual=Math.min(incomeTarget,incomeVisual+Math.max(dt*12,(incomeTarget-incomeVisual)*Math.min(1,dt*7)));
 if(incomeTarget-incomeVisual<.4)incomeVisual=incomeTarget;
 const v=Math.floor(incomeVisual);
 if($("income-total").textContent!==String(v))$("income-total").textContent=v;
 $("income-fill").style.width=Math.min(100,incomeVisual/D.jail.meterCeiling*100)+"%";
}

function refresh(){
 document.documentElement.lang=state.locale;
 $("role-label").textContent=L("OFFICE","CARGO");$("llcs-label").textContent=L("GAME LLCs","LLC DEL JUEGO");$("files-label").textContent=L("CASE FILES","EXPEDIENTES");
 $("identity").classList.toggle("company",state.llcs>0);
 const role=ROLES[Math.min(6,state.rank)];
 $("id-photo").hidden=!role.portrait;
 $("id-initials").hidden=!!role.portrait;
 $("id-initials").textContent=role.initials;
 if(role.portrait){$("id-photo").src="assets/portraits/"+role.portrait;$("id-photo").alt=state.rank===0?L("Fictional player portrait","Retrato del jugador ficticio"):L("Reference photo: ","Foto de referencia: ")+role.name;}
 $("id-hat").hidden=state.llcs===0||state.rank>=2;
 $("id-hat").textContent=state.rank===1?"★":"LLC";
 $("id-party").textContent=T(role.party);
 $("accounts-label").textContent=L("GAME ACCOUNTS","CUENTAS DEL JUEGO");
 const jt=jailTotals();
 $("company-label").textContent=state.jail.started?L("Company receipts","Ingresos de empresa"):L("Company balance","Saldo empresarial");
 $("company-value").textContent=state.jail.started?jt.company.toLocaleString(state.locale==="es"?"es-MX":"en-US"):"—";
 refreshIncome(jt);refreshSheriffEvidence();refreshHQ();refreshRecovery();refreshRankCrest();
 $("level-label").textContent=L("LLC LEVEL · GAME","NIVEL LLC · JUEGO");
 $("id-level").textContent=state.llcs.toLocaleString(state.locale==="es"?"es-MX":"en-US");
 const nextRank=currentOffice()?.next??state.llcs,priorRank=state.rank===0?0:(D.offices[state.rank-1]?.next??0);
 $("level-next").textContent=state.completed.president?L("MAX","MÁX"):L("NEXT: ","SIG.: ")+nextRank;
 $("level-fill").style.width=state.completed.president?"100%":Math.round(Math.max(0,Math.min(1,(state.llcs-priorRank)/Math.max(1,nextRank-priorRank)))*100)+"%";
 $("level-caption").textContent=T(D.ranks[state.rank]);
 $("rule-label").textContent=L("RULE IN VIEW","REGLA EN VISTA");
 $("rule-name").textContent=T(role.rule);
 $("rule-value").textContent=T(role.value);
 $("rule-note").textContent=L("Public record · scope in dossier","Documento · alcance en el expediente");
 $("files-label-bottom").textContent=L("CASE LEDGER","EXPEDIENTES");
 $("id-file-count").textContent=Object.keys(state.completed).length+" / "+D.offices.length;
 $("status-btn").innerHTML=esc(L("Dossier","Ficha"))+" <kbd>I</kbd>";
 $("id-label").textContent=L("PLAYER ID","IDENTIDAD");
 $("id-status").textContent=state.rank>0?L("REAL HOLDER","TITULAR REAL"):L("INDIVIDUAL","PERSONA");
 $("id-name").textContent=role.name;
 $("id-entity").textContent=state.rank>0?L("Office reference · you play Vale","Referencia del cargo · juegas como Vale"):L("Private individual","Persona física");
 $("coin-label").textContent=L("Game coins","Monedas");
 $("trade-label").textContent=state.jail.started?L("Jail / day","Cárcel / día"):L("Exchanges","Intercambios");
 $("coin-count").textContent=state.coins;
 $("trade-count").textContent=state.jail.started?jt.perDay:state.exchanges;
 $("role").textContent=T(D.ranks[state.rank]);$("llcs").textContent=state.llcs.toLocaleString(state.locale==="es"?"es-MX":"en-US");$("files").textContent=Object.keys(state.completed).length+" / "+D.offices.length;
 $("journal-btn").innerHTML=esc(L("Journal","Diario"))+" <kbd>J</kbd>";if($("trail-btn"))$("trail-btn").innerHTML=esc(L("Money trail","Ruta del dinero"))+" <kbd>T</kbd>";if($("hud-toggle"))$("hud-toggle").innerHTML=esc(document.body.classList.contains("hud-min")?L("Show panels","Mostrar paneles"):L("Hide panels","Ocultar paneles"))+" <kbd>H</kbd>";$("map-btn").innerHTML=esc(L("Map","Mapa"))+" <kbd>M</kbd>";$("lang-btn").textContent=state.locale==="en"?"ES":"EN";
 $("district").textContent=state.area==="town"?L("HARBOR DISTRICT","DISTRITO DEL PUERTO"):T(D.offices.find(o=>o.id===state.area).name).toUpperCase();
 $("quest-label").textContent=L("CURRENT OBJECTIVE","OBJETIVO ACTUAL");$("map-label").textContent=L("HARBOR DISTRICT","DISTRITO DEL PUERTO");$("map-legend").textContent=L("Current objective","Objetivo actual");
 $("controls").textContent=L("WASD / arrows • Click to walk • E interact • J journal","WASD / flechas • Clic para caminar • E interactuar • J diario");
 const o=currentOffice();
 if(o){
  $("quest-name").textContent=T(D.quests[o.id].name);
  $("quest-text").textContent=state.area===o.id?L("Approach the clerk at the desk. Press E or click the marker.","Acércate al secretario. Pulsa E o el marcador."):state.area==="town"?T(D.quests[o.id].goal):L("Return to the district, then visit the next office.","Vuelve al distrito y visita la siguiente oficina.");
  if(state.rank===0&&!state.exchangeAttempt&&state.area==="town"){
   $("quest-name").textContent=L("Make a deal","Haz un trato");
   $("quest-text").textContent=L("Approach someone and try the exchange.","Acércate a alguien e intenta el intercambio.");
  }else if(state.rank===0){
   $("quest-name").textContent=L("Get an LLC","Consigue una LLC");
   $("quest-text").textContent=state.area==="town"?L("Visit City Hall and ask about the company hat.","Visita el Ayuntamiento y pregunta por el sombrero de empresa."):state.area==="council"?L("Talk to the clerk at the desk.","Habla con el secretario del escritorio."):L("Return to town and visit City Hall.","Vuelve al distrito y visita el Ayuntamiento.");
  }else if(state.rank===1){
   if(!state.jail.started){
     $("quest-name").textContent=L("Your newfound powers","Tus nuevos poderes");
     $("quest-text").textContent=state.area==="sheriff"?L("Check the empty jail and talk to the clerk.","Revisa la cárcel vacía y habla con el secretario."):L("Visit the Sheriff's Office and meet your jail clerk.","Visita la oficina del sheriff y conoce al secretario.");
   }else if(state.jail.reviewed.length<D.jail.residents.length){
     $("quest-name").textContent=L("Go out on patrol","Salir de patrulla");
     $("quest-text").textContent=L("Patrol the district.","Patrulla el distrito.")+" "+state.jail.reviewed.length+" / "+D.jail.residents.length;
   }else if(!state.jail.imported&&!state.jail.legacy){
     $("quest-name").textContent=L("Ninety-six empty beds","Noventa y seis camas vacías");
     $("quest-text").textContent=L("The clerk has a transfer contract waiting.","El secretario tiene un contrato de traslado.");
   }else if(!state.jail.mealReviewed){
     $("quest-name").textContent=L("The food budget","El presupuesto de alimentos");
     $("quest-text").textContent=L("Review the club's food-budget proposal at the jail.","Revisa la propuesta de alimentación del club en la cárcel.");
   }else if(state.jail.imported&&state.jail.released.length&&!state.jail.paroleRefused){
     $("quest-name").textContent=L("Back to the same resident","Volver con el mismo residente");
     $("quest-text").textContent=L("Go to town.","Ve al distrito.");
   }else if(!state.jail.released.length&&!state.jail.paroleRefused){
     $("quest-name").textContent=L("The empty bed","La cama vacía");
     $("quest-text").textContent=L("Review the approved parole request.","Revisa la solicitud de libertad aprobada.");
   }else{
     $("quest-name").textContent=L("A new job","Un nuevo cargo");
     $("quest-text").textContent=L("The clerk wants to make you the auditor.","El secretario quiere nombrarte auditor.");
   }
  }else if(state.rank===2&&state.jail.started){
   $("quest-name").textContent=L("Audit your own work","Audita tu propio trabajo");
   $("quest-text").textContent=state.area==="sheriff"?L("Return to the same desk. Check the intake records and warning log.","Vuelve al mismo escritorio. Revisa los ingresos y el registro de avisos."):L("Return to the jail you just administered.","Vuelve a la cárcel que acabas de administrar.");
  }
  $("route-btn").hidden=false;$("route-btn").innerHTML=esc(L("Set route","Trazar ruta"))+" <span>◆</span>";
 }else{$("quest-name").textContent=L("The ledger is complete","El registro está completo");$("quest-text").textContent=L("Revisit any office or open the journal to review the records.","Vuelve a cualquier oficina o abre el diario para revisar los documentos.");$("route-btn").hidden=true}
 $("continue-btn").textContent=L("Continue","Continuar");$("continue-btn").disabled=!loadLocal();
 $("new-btn").textContent=L("New game","Nueva partida");$("start-lang").textContent=state.locale==="en"?"Español":"English";
 $("start-desc").textContent=L("An explorable, bilingual narrative RPG.","Un RPG narrativo, explorable y bilingüe.");
 $("start-help").textContent=L("Move with WASD, arrow keys, or tap a destination. Approach a person or doorway to interact.","Muévete con WASD, flechas o toca un destino. Acércate a una persona o puerta para interactuar.");
 lastHint="";
}
let creatorDraft={gender:null,race:null,message:""};
let creatorTimer=0;
function renderCreator(){
 const d=creatorDraft;
 $("creator-kicker").textContent=L("THE CLUB · CHARACTER SELECT","EL CLUB · SELECCIÓN DE PERSONAJE");
 $("creator-title").textContent=L("Create your character","Crea tu personaje");
 $("creator-lang").textContent=state.locale==="en"?"ES":"EN";
 $("creator-start-role").textContent=L("Outsider · 0 LLCs · 3 coins","Forastero · 0 LLC · 3 monedas");
 $("gender-label").textContent=L("Select gender","Selecciona género");
 $("race-label").textContent=L("Select race / ethnicity","Selecciona raza / etnia");
 $("creator-context").textContent=L("A fictional club's rigged menu. Satire of exclusion, not a real qualification rule.","El menú amañado de un club ficticio. Sátira de la exclusión, no un requisito real.");
 $("gender-options").innerHTML=[["male",L("Male","Hombre")],["female",L("Female","Mujer")]].map(([id,label])=>'<button data-gender="'+id+'" class="'+(d.gender===id?"selected":"")+'" aria-pressed="'+(d.gender===id)+'">'+esc(label)+'</button>').join("");
 const races=[["white",L("White","Blanco")],["black",L("Black","Negro")],["asian",L("Asian","Asiático")],["latino",L("Hispanic / Latino","Hispano / latino")],["indigenous",L("Indigenous","Indígena")],["other",L("Other","Otra")]];
 $("race-options").innerHTML=races.map(([id,label])=>'<button data-race="'+id+'" aria-disabled="'+(id!=="white")+'" aria-pressed="'+(d.race===id)+'" title="'+esc(id==="white"?L("Available","Disponible"):L("Unavailable for selection","No disponible para seleccionar"))+'" class="'+(d.race===id?"selected":"")+'">'+esc(label)+(id!=="white"?' <span aria-hidden="true">🔒</span>':'')+'</button>').join("");
 $("creator-message").textContent=d.message;
 $("creator-cancel").textContent=L("Back","Volver");
 $("creator-play").textContent=L("Enter the game","Entrar al juego");
 $("creator-play").disabled=d.gender!=="male"||d.race!=="white";
}
function openCreator(){
 clearTimeout(creatorTimer);creatorDraft={gender:null,race:null,message:""};
 $("start").hidden=true;$("creator").hidden=false;renderCreator();
}
function chooseLang(){
 state.locale=state.locale==="en"?"es":"en";refresh();save();if(!$("creator").hidden){creatorDraft.message="";renderCreator();}if(modal){
  const m=modal;if(m.kind==="journal")journal();else if(m.kind==="map")mapDialog();else if(m.kind==="menu")menu();else if(m.kind==="case")caseDialog(m.id);else if(m.kind==="receipt")receipt(m.id,m.choice,m.result);else if(m.kind==="audit")auditDialog(m.count||0,m.dodged||false);else if(m.kind==="exchange")exchangeDialog(m.npc,m.phase);else if(m.kind==="formation")formation(m.beat);else if(m.kind==="dossier")dossier();else if(m.kind==="promotion")promotionScene(m.stage,false,!!m.replay);else if(m.kind==="jail-desk")jailDesk();else if(m.kind==="custody")custodyDialog(m.id,!!m.filed);else if(m.kind==="club-protected")clubProtected(m.id);else if(m.kind==="self-audit")selfAuditDialog();else if(m.kind==="auditor-promotion")auditorPromotion(m.stage);else if(m.kind==="office-promotion")officePromotion(m.office);else if(m.kind==="legislation")legislationDialog();else if(m.kind==="presidency")presidencyDialog(m.step);else if(m.kind==="campaign-end")campaignEnd();else if(m.kind==="hq")hqDialog();else if(m.kind==="growth")growthDialog();else if(m.kind==="jail-ledger")jailLedger();else if(m.kind==="parole")paroleDialog(m.stage);else if(m.kind==="meal-review")mealReview(m.stage);else if(m.kind==="transfer")transferDialog(m.stage);else if(m.kind==="return-case")returnDialog(m.stage);else if(m.kind==="return-escort")returnEscort();else if(m.kind==="intake-escort")intakeEscort();else if(m.kind==="intake-arrival")intakeArrival(m.id);else closeModal();
 }
}
function moveToward(dx,dy){
 const beforeX=state.x,beforeY=state.y;
 if(G.passable(state.area,state.x+dx,state.y))state.x+=dx;
 if(G.passable(state.area,state.x,state.y+dy))state.y+=dy;
 if(Math.abs(dx-dy)>.0001)state.facing=dx-dy>=0?1:-1;
 state.moving=Math.hypot(state.x-beforeX,state.y-beforeY)>.0001;
 return Math.hypot(state.x-beforeX,state.y-beforeY)
}
function sceneLocked(){return !!state.pendingGrowth||!!state.pendingPromotion||!!state.jail.returnScene||!!state.jail.pendingIntake;}
function resumeRequiredScene(){
 if(state.jail.pendingIntake){intakeEscort();return true;}
 if(state.jail.returnScene){returnEscort();return true;}
 if(state.pendingGrowth){growthDialog();return true;}
 if(state.pendingPromotion==="auditor"){auditorPromotion();return true;}
 if(state.pendingPromotion==="senator"||state.pendingPromotion==="governor"){officePromotion(state.pendingPromotion);return true;}
 if(state.pendingPromotion){promotionScene(state.pendingPromotion);return true;}
 return false;
}
function requestScene(fn){if(!started)return;if(sceneLocked()){if(!modal||$("overlay").hidden)resumeRequiredScene();return;}fn();}
function refreshRecovery(){
 let b=$("quick-town");if(!b){b=document.createElement("button");b.id="quick-town";b.className="view-toggle";$("route-btn").after(b);b.addEventListener("click",()=>requestScene(exitToTown));}
 b.hidden=!started||state.area==="town";b.textContent=L("Go to town","Volver al distrito");
 let r=$("recovery-btn");if(!r){r=document.createElement("button");r.id="recovery-btn";r.className="view-toggle recovery-btn";b.after(r);r.addEventListener("click",recoverPlayer);}
 r.hidden=!started;r.textContent=L("Unstick / resume","Desatascar / continuar");
}
function recoverPlayer(){
 if(!started)return;
 if(sceneLocked()){resumeRequiredScene();return;}
 closeModal();stop();
 if(state.area!=="town"){exitToTown();return;}
 if(!G.passable("town",state.x,state.y)){const p=G.nearestCell("town",state.x,state.y);state.x=p?p.x+.5:D.world.start.x;state.y=p?p.y+.5:D.world.start.y;}
 world.resetCamera(state,state.area);refresh();save();$("world").focus();
 toast(L("Ready to move.","Listo para moverte."));
}
function exitToTown(){
 if(state.area==="sheriff"&&state.rank===1&&state.jail.released.length&&state.jail.releaseWalk?.area==="sheriff"){releaseToStreet();return;}
 if(state.area==="town"){closeModal();return;}
 const o=D.offices.find(x=>x.id===state.area);if(!o)return;
 closeModal();stop();state.area="town";state.x=o.door.x;state.y=o.door.y+.55;
 if(!G.passable("town",state.x,state.y))state.y=o.door.y;
 world.resetCamera(state,"town");refresh();save();
}
function enterOffice(area){
 const p=G.dims(area).spawn;closeModal();stop();state.area=area;state.x=p.x;state.y=p.y;
 world.resetCamera(state,area);refresh();save();
}
function nearTarget(max=1.6){
 let best=null,dist=max;
 for(const t of G.targets(state.area,state)){let d=Math.hypot(state.x-t.x,state.y-t.y);if(d<=dist){best=t;dist=d}}
 return best;
}
function go(to,target=null){
 if(modal||!started||sceneLocked())return;
 points=G.route(state.area,state,to);queued=target;pressed.clear();
 if(!points.length){
  if(target&&Math.hypot(state.x-target.x,state.y-target.y)<=1.6){queued=null;interact(target)}
  else if(Math.hypot(state.x-to.x,state.y-to.y)>.4){queued=null;toast(L("No clear path","No hay un camino libre"))}
 }
}
function update(dt){
 if(!started||modal||sceneLocked()){state.moving=false;return}
 if(!G.passable(state.area,state.x,state.y)){const p=G.nearestCell(state.area,state.x,state.y);if(p){state.x=p.x+.5;state.y=p.y+.5;stop();save();}else{recoverPlayer();}return;}
 let left=pressed.has("left"),right=pressed.has("right"),up=pressed.has("up"),down=pressed.has("down");
 let sx=(right?1:0)-(left?1:0),sy=(down?1:0)-(up?1:0);
 if(sx||sy){
  points=[];queued=null;const dx=sx+sy,dy=sy-sx;const norm=Math.hypot(dx,dy);
  moveToward(dx/norm*dt*4.35,dy/norm*dt*4.35);
 }else if(points.length){
  const p=points[0],dx=p.x-state.x,dy=p.y-state.y,d=Math.hypot(dx,dy),step=dt*4.35;
  if(d<=Math.max(.075,step)){
   if(G.passable(state.area,p.x,p.y)){state.x=p.x;state.y=p.y}
   points.shift();state.moving=true;
  }else{
   const moved=moveToward(dx/d*step,dy/d*step);
   if(moved<.0001){points=[];queued=null;toast(L("Path blocked","Camino bloqueado"));}
  }
 }else{
  state.moving=false;
  if(queued){const t=G.targets(state.area,state).find(v=>v.id===queued.id&&v.type===queued.type);queued=null;if(t){if(Math.hypot(t.x-state.x,t.y-state.y)<1.55)interact(t);else if(t.released)go(t,t)}}
 }
 G.updateWander(dt,state,!!points.length||!!queued);crowdTick(dt);
 const near=nearTarget();
 const hint=near?L("E  ·  ","E  ·  ")+T(near.name)+(near.type==="door"&&near.rank>state.rank?L(" (locked)"," (cerrado)"):""):"";
 if(hint!==lastHint){$("hint").textContent=hint;lastHint=hint;placeHint()}
 saveTime+=dt;if(saveTime>2.0){saveTime=0;save()}
}
function placeHint(){const id=$("identity"),h=$("hint");if(!id||!h)return;const r=id.getBoundingClientRect();if(r.height&&r.top>innerHeight*.5)h.style.bottom=Math.round(innerHeight-r.top+14)+"px";else h.style.bottom=""}
window.addEventListener("resize",placeHint);
let spawnClock=0;
function crowdTick(dt){
 const j=state.jail;
 if(state.rank!==1||!j.imported||state.area!=="town"||(j.released.length&&!j.paroleRefused)||j.suspects.length>=2){spawnClock=0;return}
 spawnClock+=dt;if(spawnClock<(j.suspectSeq?18:6))return;spawnClock=0;spawnSuspect();
}
function spawnSuspect(){
 const j=state.jail,people=G.targets("town",state).filter(t=>t.type==="npc");
 for(let k=0;k<60;k++){
  const x=5.5+Math.floor(Math.random()*29),y=3.5+Math.floor(Math.random()*22);
  if(!G.passable("town",x,y,.45)||D.offices.some(o=>Math.hypot(o.door.x-x,o.door.y-y)<3)||Math.hypot(state.x-x,state.y-y)<4||people.some(n=>Math.hypot(n.x-x,n.y-y)<2))continue;
  j.suspects.push({...G.suspectProfile(j.suspectSeq),x,y});j.suspectSeq++;
  toast(L("The club added a new name to the list.","El club añadió un nombre nuevo a la lista."));refresh();save();return;
 }
}
function suspectDialog(id){
 const n=state.jail.suspects.find(s=>s.id===id);if(!n)return;
 const v=D.voices["arrest-"+(1+(Number(id.slice(8))||0)%4)];
 openModal({kind:"suspect",id},'<div class="body"><div class="eyebrow">'+esc(L("THE CLUB'S LIST","LA LISTA DEL CLUB"))+'</div><h2>'+esc(T(n.name))+'</h2><p>'+esc(T(n.file))+'</p>'+(v?'<p class="sheriff-quip">“'+esc(state.locale==="es"?v.es:v.en)+'”</p>':'')+'<p>'+esc(L("He is on the club's list. The supporting review is unfinished.","Está en la lista del club. La revisión de respaldo está sin terminar."))+'</p>'+jailMeter()+'<div class="choices"><button class="primary" data-action="suspect-arrest" data-value="'+esc(id)+'">'+esc(L("Arrest","Arrestar"))+'</button><button data-action="close">'+esc(L("Leave him be","Dejarlo en paz"))+'</button></div></div>');
}
function bookSuspect(id){
 const j=state.jail,i=j.suspects.findIndex(s=>s.id===id);if(i<0)return null;
 const before=jailTotals().people,n=j.suspects.splice(i,1)[0];delete n.x;delete n.y;j.extras.push(n);
 refresh();save();return before>=D.jail.capacity;
}
function suspectArrest(id){
 if(state.rank!==1||!state.jail.suspects.some(s=>s.id===id))return;
 if(jailTotals().people>=D.jail.capacity&&!state.jail.matSeen){noBedsDialog(id);return}
 const onMat=bookSuspect(id);sound();closeModal();
 toast(onMat?L("No bed. Another mat on the floor. Receipts +"+D.jail.dailyReceipt+" a day. “Man, the floor?”","Sin cama. Otra colchoneta en el piso. Ingresos +"+D.jail.dailyReceipt+" al día. “¿En serio, el piso?”"):L("Booked into the empty bed.","Ingresado en la cama libre."));
}
function noBedsDialog(id){
 const n=state.jail.suspects.find(s=>s.id===id);if(!n)return;const j=jailTotals();
 openModal({kind:"no-beds",id},'<div class="body"><div class="eyebrow">'+esc(L("NO BEDS","SIN CAMAS"))+'</div><h2>'+esc(j.people+" / "+D.jail.capacity+L(". Every bed is taken.",". Todas las camas están ocupadas."))+'</h2><p class="sheriff-quip">'+esc(L("“We're out of beds, Sheriff. Where do I put "+T(n.name)+"?”","“Nos quedamos sin camas, sheriff. ¿Dónde pongo a "+T(n.name)+"?”"))+'</p><div class="choices"><button class="primary" data-action="mat-yes" data-value="'+esc(id)+'">'+esc(L("Give him a mat. Jail ain't supposed to be fun.","Dale una colchoneta. La cárcel no tiene que ser divertida."))+'</button><button data-action="mat-no" data-value="'+esc(id)+'">'+esc(L("Turn him away","Rechazarlo"))+'</button></div></div>');
}
function matBooked(id,turned){
 const before=jailTotals().perDay;state.jail.matSeen=true;bookSuspect(id);const j=jailTotals();sound();
 openModal({kind:"mat-booked"},'<div class="body"><div class="eyebrow">'+esc(L("A MAT ON THE FLOOR","UNA COLCHONETA EN EL PISO"))+'</div><h2>'+esc(L("He sleeps on the floor.","Duerme en el piso."))+'</h2>'+(turned?'<p class="sheriff-quip">'+esc(L("Clerk: “We don't turn anybody away, Sheriff. Floor it is.”","Secretario: “Aquí no rechazamos a nadie, sheriff. Al piso.”"))+'</p>':'')+'<p class="sheriff-quip">'+esc(L("“Jail ain't supposed to be fun.”","“La cárcel no tiene que ser divertida.”"))+'<small class="firsthand">'+esc(L("A line heard firsthand inside the system.","Una frase oída de primera mano dentro del sistema."))+'</small></p><p class="inmate-quip">'+esc(L("From the floor: “On the floor? No pillow, nothing?”","Desde el piso: “¿En el piso? ¿Sin almohada, sin nada?”"))+'</p><p class="sheriff-quip">'+esc(L("Deputy: “You'll be okay. It's only temporary.”","Agente: “Vas a estar bien. Es solo temporal.”"))+'</p><p>'+esc(L("Facility receipts per day: "+before+" → "+j.perDay+". The crowding falls on the people inside. For the jail it is one more paid body, and you can keep booking.","Ingresos de la cárcel por día: "+before+" → "+j.perDay+". El hacinamiento recae en quienes están dentro. Para la cárcel es un cuerpo más que paga, y puedes seguir ingresando gente."))+'</p>'+jailMeter()+'<div class="footer"><span class="note">'+esc(L("The practice and the phrase are real; the records are below.","La práctica y la frase son reales; los documentos están abajo."))+'</span><button class="primary" data-action="close">'+esc(L("Continue","Continuar"))+'</button></div></div>');
}
function interact(t){
 if(!started||modal)return;
 if(t)t=G.targets(state.area,state).find(v=>v.type===t.type&&v.id===t.id);else t=nearTarget();
 if(!t){toast(L("Move closer to a person or doorway.","Acércate a una persona o puerta."));return;}
 if(Math.hypot(t.x-state.x,t.y-state.y)>1.55){go(t,t);return;}
 stop();sound();
 if(t.type==="door"){
  if(t.rank>state.rank){toast(L("Locked · Complete your current objective first.","Cerrado · Completa primero tu objetivo actual."));return}
  state.area=t.id;const spawn=G.dims(t.id).spawn;state.x=spawn.x;state.y=spawn.y;
  world.resetCamera(state,state.area);refresh();save();toast(T(t.name));
 }else if(t.type==="exit"){
  const o=D.offices.find(x=>x.id===state.area);state.area="town";state.x=o.door.x;state.y=o.door.y+.55;
  if(!G.passable("town",state.x,state.y)){state.x=o.door.x;state.y=o.door.y}
  world.resetCamera(state,"town");refresh();save();
 }else if(t.type==="npc"){
  if(t.suspect&&state.rank===1){suspectDialog(t.id);return;}
  if(t.released&&state.rank===1&&state.jail.imported&&!state.jail.paroleRefused)returnDialog("encounter");
  else if(t.released)openModal({kind:"talk"},'<div class="body"><div class="eyebrow">'+esc(L("BACK IN TOWN","DE VUELTA EN EL DISTRITO"))+'</div><h2>'+esc(T(t.name))+'</h2><p>'+esc(L("I am back home now.","Ya estoy en casa."))+'</p><button data-action="close">'+esc(L("Continue","Continuar"))+'</button></div>');
  else if(t.custodyCase&&state.rank===1&&state.jail.started)custodyDialog(t.id,false);
  else if(t.company&&state.rank>=1&&state.jail.started)clubProtected(t.id);
  else if(t.custodyCase)openModal({kind:"talk"},'<div class="body"><h2>'+esc(T(t.name))+'</h2><p>'+esc(L("The intake file is closed.","El expediente está cerrado."))+'</p><button data-action="close">'+esc(L("Return","Volver"))+'</button></div>');
  else exchangeDialog(t.id,0);
 }else if(t.type==="case")caseDialog(state.area);
}
function setRoute(){
 if(sceneLocked()){resumeRequiredScene();return;}
 if(modal)return;
 const o=currentOffice();if(!o){if(state.area!=="town")exitToTown();return;}
 const ts=G.targets(state.area,state);const targetId=activeId();const t=ts.find(t=>t.id===targetId);if(t?.type==="exit"){exitToTown();return;}if(t)go(t,t);
}
const REC_SEEN_KEY="game-of-loans.records-seen";
function recordsSeen(){try{return JSON.parse(localStorage.getItem(REC_SEEN_KEY)||"[]")}catch(e){return []}}
function markRecordsSeen(ids){const s=recordsSeen();let ch=false;for(const id of ids)if(D.hints?.[id]?.record&&!s.includes(id)){s.push(id);ch=true}if(ch)try{localStorage.setItem(REC_SEEN_KEY,JSON.stringify(s))}catch(e){}}
function recLinks(list){return '<div class="hint-links">'+list.map(x=>'<a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer">'+esc(T(x.label))+' ↗</a>').join("")+'</div>'}
function recordHint(id){
 const h=D.hints[id];
 const stats=h.stats?'<div class="rec-stats">'+h.stats.map(s=>'<div class="rec-stat"><b>'+esc(T(s.value))+'</b><span>'+esc(T(s.label))+'</span></div>').join("")+'</div>':"";
 let cmp="";
 if(h.compare){const max=Math.max(...h.compare.rows.map(r=>r.amount));cmp='<div class="rec-compare"><small>'+esc(T(h.compare.unit))+'</small>'+h.compare.rows.map(r=>'<div class="rec-row"><span>'+esc(T(r.label))+'</span><b>'+esc(T(r.display))+'</b><div class="rec-bar"><i style="width:'+Math.max(3,Math.round(r.amount/max*100))+'%"></i></div></div>').join("")+'</div>';}
 const open=!recordsSeen().includes(id);
 return '<details class="evidence-hint record-hint" data-hint="'+esc(id)+'"'+(open?' open':'')+'><summary><span class="rec-badge">'+esc(L("IN THE RECORDS","EN LOS DOCUMENTOS"))+'</span><span>'+esc(T(h.question))+'</span><span class="hint-chevron" aria-hidden="true">⌄</span></summary><div class="hint-content"><small>'+esc(T(h.context))+'</small>'+stats+cmp+'<p>'+esc(T(h.text))+'</p>'+recLinks(h.sources)+'</div></details>';
}
function trailHTML(all){
 const hops=D.trail||[];
 return '<ol class="money-trail">'+hops.map((h,i)=>{
  const open=all||h.rank<=state.rank;
  if(!open){const o=D.offices.find(x=>x.rank===h.rank);return '<li class="trail-hop locked"><span class="trail-n">'+(i+1)+'</span><div><b>'+esc(T(h.step))+'</b><p>'+esc(L("Unlocks at ","Se abre en "))+esc(o?T(o.name):"")+'</p></div></li>'}
  return '<li class="trail-hop'+(h.stop?' stop':'')+'"><span class="trail-n">'+(i+1)+'</span><div><small>'+esc(T(h.step))+'</small><b class="trail-value">'+esc(T(h.value))+'</b><p>'+esc(T(h.text))+'</p>'+recLinks(h.sources)+'</div></li>';
 }).join("")+'</ol>';
}
function moneyTrail(){
 const n=(D.trail||[]).filter(h=>h.rank<=state.rank).length;
 openModal({kind:"money-trail"},'<div class="body"><div class="eyebrow">'+esc(L("FOLLOW THE MONEY · REAL RECORDS","SIGUE EL DINERO · DOCUMENTOS REALES"))+'</div><h2>'+esc(L("Where the detention dollar goes","Adónde va el dólar de la detención"))+'</h2><p>'+esc(L("The game is satire. This trail is not: each step is a public record, linked to its source. Each office you reach opens another step.","El juego es sátira. Esta ruta no: cada paso es un documento público con su fuente. Cada cargo que alcanzas abre otro paso."))+'</p>'+trailHTML(false)+'<div class="footer"><span class="note">'+esc(L(n+" of "+(D.trail||[]).length+" steps open",n+" de "+(D.trail||[]).length+" pasos abiertos"))+'</span><button class="primary" data-action="close">'+esc(L("Return","Volver"))+'</button></div></div>');
}
function optionalHint(id){
 if(D.hints?.[id]?.record)return recordHint(id);
 const h=D.hints?.[id];if(!h)return "";
 const bars=h.bars?'<div class="hint-bars">'+h.bars.map(b=>'<div class="hint-bar-row"><span>'+esc(T(b.label))+'</span><b>'+Number(b.value).toLocaleString(state.locale==="es"?"es-MX":"en-US")+'%</b><div class="hint-bar"><i style="width:'+Math.max(0,Math.min(100,b.value))+'%"></i></div></div>').join("")+'</div>':"";
 return '<details class="evidence-hint" data-hint="'+esc(id)+'"><summary><span class="hint-question">?</span><span>'+esc(T(h.question))+'</span><span class="hint-chevron" aria-hidden="true">⌄</span></summary><div class="hint-content"><small>'+esc(T(h.context))+'</small>'+bars+'<p>'+esc(T(h.text))+'</p><div class="hint-links">'+h.sources.map(x=>'<a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer">'+esc(T(x.label))+' ↗</a>').join("")+'</div></div></details>';
}
function hintsForModal(m){
 const rec=[];
 if(m.kind==="formation")rec.push("rec-passthrough");
 if(m.kind==="jail-desk"||m.kind==="jail-ledger"||m.kind==="transfer")rec.push("rec-rates");
 if(m.kind==="transfer")rec.push("rec-guarantee");
 if(m.kind==="meal-review"||m.kind==="jail-ledger")rec.push("rec-commissary");
 if(m.kind==="self-audit"||m.kind==="audit")rec.push("rec-audit");
 if(m.kind==="legislation")rec.push(state.rank>=4?"rec-camp57":"rec-threshold");
 if((m.kind==="case"||m.kind==="receipt")&&m.id==="senate")rec.push("rec-federal");
 if(m.kind==="presidency")rec.push("rec-president","rec-guarantee");
 if(m.kind==="no-beds"||m.kind==="mat-booked")rec.push("rec-overcrowd");
 if(m.kind==="suspect")rec.push("disparity","club");
 return rec.filter(id=>D.hints?.[id]).concat(hintsForModalBase(m));
}
function hintsForModalBase(m){
 if(m.kind==="custody"||m.kind==="club-protected")return ["disparity","club"];
 if(m.kind==="jail-desk"||m.kind==="jail-ledger")return ["disparity","club","meals"];
 if(m.kind==="parole"||m.kind==="return-case")return ["parole","recidivism"];
 if(m.kind==="meal-review")return ["meals","transfer"];
 if(m.kind==="transfer")return ["transfer","disparity"];
 if(m.kind==="self-audit"||m.kind==="audit")return ["audit","successor","disparity"];
 return [];
}

function openModal(m,html){
 stopVoice();stopSiren();stop();modal=m;$("overlay").classList.remove("promotion");$("overlay").classList.toggle("compact",["talk","exchange","formation","case","receipt","audit","custody","jail-desk","club-protected","self-audit","parole","meal-review","transfer","return-case"].includes(m.kind));$("overlay").hidden=false;
 $("panel").innerHTML='<button class="close" data-action="close" aria-label="'+esc(L("Close","Cerrar"))+'">×</button>'+html;
 const body=$("panel").querySelector(".body");
 if(body){const ids=hintsForModal(m);if(ids.length){const stack=document.createElement("div");stack.className="hint-stack";stack.innerHTML=ids.map(optionalHint).join("");body.appendChild(stack);markRecordsSeen(ids);if(state.rank===1&&state.jail.started&&["custody","club-protected","transfer","return-case"].includes(m.kind)){const h=stack.querySelector('details[data-hint="'+(m.kind==="return-case"?"recidivism":"disparity")+'"]');if(h)h.open=true;}}}
 attachVoice(m);$("panel").scrollTop=0;$("panel").focus();
}
function closeModal(){stopVoice();stopSiren();modal=null;$("overlay").classList.remove("compact","promotion");$("overlay").hidden=true;$("panel").innerHTML="";pressed.clear();if(started)$("world").focus()}
function head(o,title,tag,art){
 return '<img class="art" src="assets/'+esc(art||o.art)+'" alt=""><div class="body"><div class="eyebrow">'+esc(tag)+'</div><h2>'+esc(title)+'</h2>';
}
function exchangeDialog(npcId,phase=0){
 const n=D.extras.find(n=>n.id===npcId);if(!n)return;
 const corp=state.llcs>0,done=state.interactions[n.id];
 const title=corp?L("Company encounter","Encuentro empresarial"):L("Proposed exchange","Intercambio propuesto");
 let html='<div class="body"><div class="eyebrow">'+esc(L("STREET ENCOUNTER","ENCUENTRO EN LA CALLE"))+'</div><h2>'+esc(T(n.name))+'</h2>';
 html+='<div class="exchange-diagram"><div><strong>'+esc(corp?"Vale Holdings LLC":"Vale")+'</strong>'+esc(corp?L("Same person, new label","Misma persona, otro nombre"):L("Private individual","Persona física"))+'</div><div class="coin-glyph">$</div><div><strong>'+esc(T(n.name))+'</strong>'+esc(L("Fictional deal","Trato ficticio"))+'</div></div>';
 if(phase===0){
  html+='<p>'+esc(L("The club proposes a payment for an official favor. What will its ridiculous interface say?","El club propone un pago por un favor oficial. ¿Qué dirá su interfaz ridícula?"))+'</p><div class="choices"><button class="primary" data-action="exchange-attempt">'+esc(L("Try the exchange","Intentar intercambio"))+'</button><button data-action="close">'+esc(L("Walk away","Alejarse"))+'</button></div>';
 }else if(!corp){
  html+='<div class="exchange-stamp">'+esc(L("BRIBE!","¡SOBORNO!"))+'</div><p style="margin-top:11px;font-weight:700">'+esc(L("EW! YOU DON'T HAVE AN LLC! THAT'S A BRIBE!","¡GUÁCALA! ¡NO TIENES UNA LLC! ¡ESO ES UN SOBORNO!"))+'</p><p>'+esc(L("The club points toward City Hall.","El club señala el Ayuntamiento."))+'</p><div class="choices"><button class="primary" data-action="exchange-cityhall">'+esc(L("Find City Hall","Ir al Ayuntamiento"))+'</button><button data-action="close">'+esc(L("Keep exploring","Seguir explorando"))+'</button></div>';
 }else{
  html+='<div class="exchange-stamp approved">'+esc(L("BUSINESS!","¡NEGOCIO!"))+'</div><p style="margin-top:11px;font-weight:700">'+esc(L("Oh! It's your COMPANY doing it, not YOU! It's a BUSINESS now!","¡Ah! ¡Lo hace tu EMPRESA, no TÚ! ¡Ahora es un NEGOCIO!"))+'</p><p>'+esc(L("Same people. Same proposed favor. Different hat.","Mismas personas. Mismo favor propuesto. Otro sombrero."))+'</p><div class="exchange-count">'+esc(L("Exchange recorded.","Intercambio registrado."))+'</div><div class="choices"><button class="primary" data-action="close">'+esc(L("Continue","Continuar"))+'</button></div>';
 }
 html+='</div>';openModal({kind:"exchange",npc:npcId,phase},html);
}
function formation(beat=0){
 const o=D.offices.find(o=>o.id==="council");
 const beats=[
  {title:L("The clerk has a suggestion","El secretario tiene una sugerencia"),body:L("The clerk leans across the desk. “You don't have a company hat? Oh, dear. If you don't have one... they'll get you...”","El secretario se inclina sobre el escritorio. «¿No tienes un sombrero de empresa? Ay, no. Si no tienes uno... te van a atrapar...»"),next:L("Who?","¿Quiénes?")},
  {title:L("THE WATCHDOGS!","¡LOS VIGILANTES!"),body:L("THE AUDITORS! THE NOSEY LITTLE PEOPLE WITH THEIR NOSEY LITTLE QUESTIONS!","¡LOS AUDITORES! ¡ESOS METICHES CON SUS PREGUNTITAS METICHES!"),next:L("So what's an LLC?","¿Y qué es una LLC?")},
  {title:L("A company hat","Un sombrero de empresa"),body:L("An LLC has a separate legal identity. The club acts as though that means its owner becomes someone else. Look at Vale: he's still Vale.","Una LLC tiene identidad jurídica separada. El club actúa como si su dueño se convirtiera en otra persona. Mira a Vale: sigue siendo Vale."),next:null}
 ];
 const b=beats[Math.min(2,Math.max(0,beat))];
 let html=head(o,b.title,L("CITY HALL · COMPANY CLERK","AYUNTAMIENTO · SECRETARIO DE EMPRESAS"),beat===2?"accept.webp":"chamber.webp");
 html+='<p>'+esc(b.body)+'</p>';
 if(beat===2)html+='<div class="choices"><button class="primary" data-action="form-llc">'+esc(L("Form an LLC","Formar una LLC"))+'</button><button data-action="close">'+esc(L("Decline — return later","Rechazar — volver después"))+'</button></div>';
 else html+='<div class="choices"><button class="primary" data-action="formation-next">'+esc(b.next)+'</button><button data-action="close">'+esc(L("Decline — return later","Rechazar — volver después"))+'</button></div>';
 html+='<div class="footer"><span class="note">'+esc(L("City Hall · company clerk","Ayuntamiento · secretario de empresas"))+'</span></div></div>';
 openModal({kind:"formation",id:"council",beat},html);
}
function rosterGrid(){
 const all=D.jail.cells.flatMap(c=>G.jailBayBeds(c,state)).map(b=>b.resident);
 const occupied=all.filter(Boolean),floor=G.floorSleepers(state),black=occupied.filter(n=>n.castRace==="Black").length+floor.filter(n=>n.castRace==="Black").length,white=occupied.filter(n=>n.castRace==="White").length+floor.filter(n=>n.castRace==="White").length;
 return '<div class="roster-summary'+(floor.length?' over':'')+'"><b>'+(occupied.length+floor.length)+' / '+D.jail.capacity+'</b><span>'+esc(L("Black","Personas negras"))+': '+black+' · '+esc(L("White","Personas blancas"))+': '+white+'</span></div><div class="roster-grid" role="img" aria-label="'+esc(L("Fictional jail roster: ","Registro ficticio: ")+black+' '+L("Black, ","negras, ")+white+' '+L("white","blancas"))+'">'+Array.from({length:D.jail.capacity},(_,i)=>all[i]?'<i class="roster-person" data-cast="'+all[i].castRace+'" style="--skin:'+all[i].skin+'"></i>':'<i class="roster-vacant" aria-hidden="true"></i>').join("")+'</div>'+(floor.length?'<div class="roster-floor"><small>'+esc(L("On floor mats: ","En colchonetas en el piso: "))+floor.length+'</small><div class="roster-floor-row">'+floor.slice(0,80).map(n=>'<i class="roster-person roster-mat" style="--skin:'+n.skin+'"></i>').join("")+'</div><p class="roster-complaint">“'+esc(T(G.floorComplaints[floor.length%G.floorComplaints.length]))+'”</p><small class="roster-note">'+esc(L("Complaints from the floor: "+floor.length+". They change nothing on the ledger.","Quejas desde el piso: "+floor.length+". No cambian nada en las cuentas."))+'</small></div>':'');
}
let sheriffEvidenceKey="";
function refreshSheriffEvidence(){
 $("game").classList.toggle("in-jail",started&&state.area==="sheriff");
 let box=$("sheriff-evidence");if(!box){box=document.createElement("section");box.id="sheriff-evidence";box.className="sheriff-evidence";$("quest").appendChild(box);}
 const show=started&&state.rank===1&&(state.jail.started||state.area==="sheriff");box.hidden=!show;
 if(!show){sheriffEvidenceKey="";return}
 const key=[state.locale,state.area,state.jail.reviewed.length,state.jail.imported,state.jail.released.length,state.jail.returned,state.jail.mealMemo].join(":");
 if(key===sheriffEvidenceKey)return;sheriffEvidenceKey=key;
 box.innerHTML='<div class="evidence-kicker">'+esc(L("ORLEANS PARISH · 2024","ORLEANS · 2024"))+'</div><p class="evidence-stat"><b>88%</b> '+esc(L("Black jail population","población carcelaria negra"))+'<br><b>56.1%</b> '+esc(L("Black parish residents (2023)","residentes negros (2023)"))+'<br><b>4.7×</b> '+esc(L("Black vs. white detention rate","tasa de detención negra vs. blanca"))+'</p>'+optionalHint("disparity")+(state.area==="sheriff"?'<details class="dorm-display"><summary>'+esc(L("Dorm roster (100 beds)","Registro del dormitorio (100 camas)"))+'</summary>'+rosterGrid()+'</details><button id="jail-zoom-btn" class="view-toggle">'+esc(world.jailOverview===false?L("View all 50 bunks","Ver las 50 literas"):L("Zoom in","Acercar"))+'</button>':'');
 const zoom=$('jail-zoom-btn');if(zoom)zoom.onclick=()=>{world.setJailOverview(world.jailOverview===false,state);zoom.textContent=world.jailOverview===false?L("View all 50 bunks","Ver las 50 literas"):L("Zoom in","Acercar");};
}
function jailMeter(){
 const j=jailTotals();
 return '<div class="jail-meter">'+rosterGrid()+'<div class="jail-stats"><div><small>'+esc(L("Facility / day","Cárcel / día"))+'</small><b>'+j.perDay+'</b></div><div><small>'+esc(L("Facility receipts","Ingresos de cárcel"))+'</small><b>'+j.gross+'</b></div><div><small>'+esc(L("Service receipts","Ingresos de servicios"))+'</small><b>'+j.services+'</b></div></div><div class="jail-unit">'+esc(L("Game units · day ","Unidades del juego · día "))+j.days+'</div></div>';
}
function jailDesk(){
 if(state.jail.started&&state.jail.reviewed.length===4){
   if(!state.jail.imported&&!state.jail.legacy){transferDialog("offer");return;}
   if(!state.jail.mealReviewed&&(state.jail.imported||state.jail.released.length)){mealReview();return;}
   if(state.jail.imported&&state.jail.released.length){paroleDialog("walking");return;}
   if(!state.jail.paroleRefused&&!state.jail.legacy){paroleDialog();return;}
 }
 let html='<div class="body"><h2>'+esc(L("Sheriff's office","Oficina del sheriff"))+'</h2>'+jailMeter();
 if(!state.jail.started)html+='<p>'+esc(L("A hundred beds. Not a soul in here!","Cien camas. ¡Ni un alma!"))+'</p><button class="primary" data-action="jail-start">'+esc(L("Go out on patrol","Salir de patrulla"))+'</button>';
 else if(state.jail.reviewed.length<4)html+='<button class="primary" data-action="go-town">'+esc(L("Go to town","Volver al distrito"))+'</button>';
 else html+='<p>'+esc(L("Hey! We're in trouble. We need oversight.","¡Oye! Estamos en problemas. Necesitamos supervisión."))+'</p><button class="primary" data-action="auditor-offer">'+esc(L("Become auditor","Convertirse en auditor"))+'</button>';
 html+='</div>';openModal({kind:"jail-desk"},html);
}
function transferDialog(stage="offer"){
 if(state.rank!==1||state.area!=="sheriff"||state.jail.reviewed.length!==4||state.jail.legacy)return;
 if(state.jail.imported)stage="result";
 let html='<div class="body contract-scene"><h2>'+esc(stage==="offer"?L("96 empty beds?!","¿96 camas vacías?"):L("Full house!","¡Casa llena!"))+'</h2>';
 html+=stage==="offer"?'<p>'+esc(L("You can make more money with a state contract. Bring in 96 more people?","Puedes ganar más con un contrato estatal. ¿Traemos a 96 personas más?"))+'</p>':'<div class="exchange-stamp approved">100 / 100</div>';
 html+='<div class="contract-metrics"><div><strong>4 / 100</strong><span>20 '+esc(L("units / day","unidades / día"))+'</span></div><div class="contract-arrow">→</div><div><strong>100 / 100</strong><span>500 '+esc(L("units / day","unidades / día"))+'</span></div></div>'+jailMeter();
 html+='<button class="primary" data-action="'+(stage==="offer"?"transfer-record":"transfer-done")+'">'+esc(stage==="offer"?L("Accept the contract","Aceptar el contrato"):L("Continue","Continuar"))+'</button></div>';openModal({kind:"transfer",stage},html);
}
function custodyDialog(id,filed=false){
 const n=D.jail.residents.find(n=>n.id===id);if(!n)return;
 const existing=state.jail.reviewed.includes(id);
 let html='<div class="body"><div class="eyebrow">'+esc(L("CUSTODY FILE","EXPEDIENTE DE CUSTODIA"))+'</div><h2>'+esc(T(n.name))+'</h2><p>'+esc(T(n.file))+'</p>';
 if(filed||existing){
  html+='<div class="exchange-stamp">'+esc(L("INTAKE RECORDED","INGRESO REGISTRADO"))+'</div>'+jailMeter();
  if(state.rank===1&&state.jail.reviewed.length===D.jail.residents.length&&!state.jail.countSeen){
    html+='<p class="sheriff-quip">'+esc(L("Hmm... no more criminals to arrest. Time to go count my monies…","Mmm... no quedan delincuentes a quienes arrestar. Hora de contar mi dinerito…"))+'</p><button class="primary" data-action="count-money">'+esc(L("Return to the jail","Volver a la cárcel"))+'</button>';
  }else{
    html+='<p>'+esc(L("The system has moved this case to the jail roster.","El sistema trasladó este caso al registro de la cárcel."))+'</p><button class="primary" data-action="close">'+esc(L("Continue","Continuar"))+'</button>';
  }
 }else{
  html+='<p>'+esc(L("The club's intake list already marks this person for custody. The supporting review is unfinished.","La lista de ingresos del club ya marca a esta persona para custodia. La revisión de respaldo está sin terminar."))+'</p><div class="choices"><button class="primary" data-action="custody-file">'+esc(L("Arrest","Arrestar"))+'</button><button data-action="close">'+esc(L("Leave for later","Dejar para después"))+'</button></div>';
 }
 html+='</div>';openModal({kind:"custody",id,filed:!!(filed||existing)},html);
}
function returnToJailForParole(){
 if(state.rank!==1||state.jail.reviewed.length!==D.jail.residents.length||state.jail.released.length)return;
 closeModal();
 state.jail.countSeen=true;state.area="sheriff";state.x=G.dims("sheriff").desk.x;state.y=G.dims("sheriff").desk.y+.65;
 if(!G.passable(state.area,state.x,state.y)){state.x=G.dims(state.area).spawn.x;state.y=G.dims(state.area).spawn.y}
 world.resetCamera(state,"sheriff");refresh();save();jailDesk();
}
function paroleDialog(stage="request"){
 if(state.rank!==1||state.area!=="sheriff"||state.jail.reviewed.length!==4)return;
 const n=D.jail.residents.find(r=>r.id===D.jail.paroleId),released=state.jail.released.includes(n.id);
 let html='<div class="body"><h2>'+esc(L("Parole","Libertad condicional"))+' — '+esc(T(n.name))+'</h2>';
 if(released){html+='<p class="sheriff-quip">'+esc(L("Now you have an empty bed! Go arrest someone to fill it.","¡Ahora tienes una cama vacía! Arresta a alguien para llenarla."))+'</p><button class="primary" data-action="release-street">'+esc(L("Go to town","Volver al distrito"))+'</button>';}
 else{
  html+='<p>'+esc(state.jail.paroleCycles?L("He's eligible again.","Vuelve a ser elegible."):L("The board approved his release.","La junta aprobó su salida."))+'</p><div class="choices"><button class="primary" data-action="parole-release">'+esc(L("Release him","Liberarlo"))+'</button>';
  if(state.jail.paroleCycles)html+='<button data-action="parole-refuse">'+esc(L("Refuse","Negarse"))+'</button>';
  html+='</div>';
 }
 html+='</div>';openModal({kind:"parole",stage:released?"walking":"request"},html);
}
let releaseRoute=[],releaseKey="";
function processApprovedRelease(){
 if(modal?.kind!=="parole"||state.rank!==1||state.area!=="sheriff"||state.jail.paroleRefused||state.jail.released.length)return;
 const id=D.jail.paroleId;
 const bed=D.jail.cells.flatMap(c=>G.jailBayBeds(c,state)).find(b=>b.resident?.id===id);
 const p=bed?{x:bed.x+1.52,y:bed.y+.5}:G.dims("sheriff").spawn;
 state.jail.released=[id];state.jail.returned=false;state.jail.paroleCycles++;state.jail.countSeen=true;
 const start=G.passable("sheriff",p.x,p.y)?p:G.dims("sheriff").spawn;
 state.jail.releaseWalk={area:"sheriff",x:start.x,y:start.y,done:false,facing:1};releaseRoute=[];releaseKey="";
 // Same fictional story day: repeated releases cannot duplicate a payment.
 postJailDay("parole:release");closeModal();refresh();save();paroleDialog("walking");
}
function releaseToStreet(){
 if(state.rank!==1||!state.jail.released.length||state.area!=="sheriff")return;
 const o=D.offices.find(o=>o.id==="sheriff"),n=D.jail.residents.find(r=>r.id===D.jail.paroleId);
 let p={x:o.door.x,y:o.door.y+.55};if(!G.passable("town",p.x,p.y))p.y=o.door.y;
 const route=G.route("town",p,n),step=route.find(v=>Math.hypot(v.x-p.x,v.y-p.y)>.35)||p;
 state.jail.releaseWalk={area:"town",x:step.x,y:step.y,done:false,facing:1};
 releaseRoute=[];releaseKey="";exitToTown();
}
function stepReleaseWalk(dt){
 const a=state.jail.releaseWalk;if(!a||a.done||!state.jail.released.length)return;
 const n=D.jail.residents.find(r=>r.id===D.jail.paroleId);
 if(!n)return;
 if(releaseKey!==a.area){releaseKey=a.area;releaseRoute=G.route(a.area,a,a.area==="sheriff"?G.dims("sheriff").exit:n);}
 const v=releaseRoute[0],speed=a.area==="sheriff"?10:1.65;
 if(v){const dx=v.x-a.x,dy=v.y-a.y,len=Math.hypot(dx,dy),step=dt*speed;
  if(len<=step){a.x=v.x;a.y=v.y;releaseRoute.shift();}else{a.x+=dx/len*step;a.y+=dy/len*step;}if(Math.abs(dx-dy)>.01)a.facing=dx-dy>0?1:-1;
  return;
 }
 if(a.area==="sheriff"){
  const o=D.offices.find(o=>o.id==="sheriff");
  a.area="town";a.x=o.door.x;a.y=o.door.y+.55;if(!G.passable("town",a.x,a.y))a.y=o.door.y;releaseKey="";
  if(state.area==="sheriff"&&!modal)exitToTown();
 }else{a.x=n.x;a.y=n.y;a.done=true;save();}
}
function returnDialog(){
 const n=D.jail.residents.find(r=>r.id===D.jail.paroleId);
 if(state.rank!==1||!state.jail.imported||state.area!=="town"||!state.jail.released.length)return;
 openModal({kind:"return-case",stage:"encounter"},'<div class="body"><h2>'+esc(T(n.name))+'</h2><p>'+esc(L("Hey, but you just let me go!","¡Oye, pero me acabas de dejar salir!"))+'</p><p class="sheriff-quip">'+esc(L("Well, beds gotta be filled.","Bueno, hay que llenar las camas."))+'</p><button class="primary" data-action="return-record">'+esc(L("Re-arrest","Volver a arrestar"))+'</button></div>');
}
let returnTimer=0;
function returnEscort(){
 if(!state.jail.returnScene)return;
 clearTimeout(returnTimer);
 openModal({kind:"return-escort"},'<div class="body escort-cutscene"><h2>'+esc(L("Back to the jail","De vuelta a la cárcel"))+'</h2><div class="escort-art" aria-label="'+esc(L("Short fictional return-to-jail scene","Breve escena ficticia de regreso a la cárcel"))+'"><div class="escort-building"><div class="escort-sign">'+esc(L("JAIL","CÁRCEL"))+'</div><div class="escort-door"></div><div class="escort-windows"><i></i><i></i></div></div><div class="escort-road"></div><div class="escort-pair"><canvas id="escort-officer" width="100" height="126"></canvas><canvas id="escort-resident" width="100" height="126"></canvas></div></div><p class="note">'+esc(L("The same person. The same empty bed.","La misma persona. La misma cama vacía."))+'</p></div>');
 for(const [id,player] of [["escort-officer",true],["escort-resident",false]]){
  const v=Object.create(G.World.prototype);v.ctx=$(id).getContext("2d");v.zoom=1.38;v.t=0;v.W=100;v.H=126;v.visible=()=>true;v.project=()=>({x:50,y:110});
  const n=D.jail.residents.find(r=>r.id===D.jail.paroleId);
  v.human(player?{x:1,y:1}:{...n,x:1,y:1},player,{...state,rank:1,area:"sheriff",moving:false,facing:1});
 }
 returnTimer=setTimeout(finishReturnScene,1700);
}
function finishReturnScene(){
 if(!state.jail.returnScene)return;
 clearTimeout(returnTimer);state.jail.returnScene=false;state.jail.released=[];state.jail.releaseWalk=null;state.jail.returned=true;releaseRoute=[];releaseKey="";
 enterOffice("sheriff");const p=G.dims("sheriff").desk;state.x=p.x;state.y=p.y;refresh();save();paroleDialog();
}
let intakeTimer=0;
function intakeEscort(){
 const id=state.jail.pendingIntake,n=D.jail.residents.find(r=>r.id===id);if(!n)return;
 clearTimeout(intakeTimer);
 openModal({kind:"intake-escort",id},'<div class="body escort-cutscene intake-cutscene"><h2>'+esc(L("Back to the jail","De vuelta a la cárcel"))+'</h2><div class="escort-art" role="img" aria-label="'+esc(L("Fictional transition to the jail","Transición ficticia a la cárcel"))+'"><div class="escort-building"><div class="escort-sign">'+esc(L("JAIL","CÁRCEL"))+'</div><div class="escort-door"></div><div class="escort-windows"><i></i><i></i></div></div><div class="escort-road"></div><div class="escort-pair"><canvas id="intake-officer" width="100" height="126"></canvas><canvas id="intake-resident" width="100" height="126"></canvas></div></div><p class="note">'+esc(L("Scripted satire · intake recorded","Sátira guionizada · ingreso registrado"))+'</p></div>');
 for(const [key,player] of [["intake-officer",true],["intake-resident",false]]){
  const v=Object.create(G.World.prototype);v.ctx=$(key).getContext("2d");v.zoom=1.38;v.t=0;v.W=100;v.H=126;v.visible=()=>true;v.project=()=>({x:50,y:110});
  v.human(player?{x:1,y:1}:{...n,x:1,y:1},player,{...state,rank:1,area:"sheriff",moving:false,facing:1});
 }
 const key=voicePlan(modal)[0],ms=D.voices[key]?.ms||1600;
 intakeTimer=setTimeout(finishIntakeScene,state.sound?Math.max(1850,ms+350):1700);
}
function finishIntakeScene(){
 const id=state.jail.pendingIntake;if(!id)return;
 clearTimeout(intakeTimer);state.jail.pendingIntake=null;
 enterOffice("sheriff");const p=G.dims("sheriff").desk;state.x=p.x;state.y=p.y;refresh();save();
 if(state.jail.reviewed.length===4)returnToJailForParole();else intakeArrival(id);
}
function intakeArrival(id){
 openModal({kind:"intake-arrival",id},'<div class="body"><h2>'+state.jail.reviewed.length+' / 100 '+esc(L("beds occupied","camas ocupadas"))+'</h2>'+jailMeter()+'<button class="primary" data-action="go-town">'+esc(L("Go out on patrol","Salir de patrulla"))+'</button></div>');
}
function mealReview(){
 if(state.rank!==1||state.area!=="sheriff"||(!state.jail.imported&&!state.jail.released.length))return;
 const art='<div class="meal-budget-scene" aria-hidden="true"><div class="meal-tray"><i></i><i></i><i></i><i></i></div><span class="meal-arrow">→</span><div class="canteen-box"><b>'+esc(L("COMMISSARY","ECONOMATO"))+'</b><div class="canteen-shelves"><i></i><i></i><i></i><i></i><i></i><i></i></div></div></div>';
 openModal({kind:"meal-review",stage:"question"},'<div class="body"><h2>'+esc(L("Food budget","Presupuesto de alimentos"))+'</h2>'+art+'<p class="sheriff-quip">'+esc(L("Minimize cost. Maximize profit.","Minimizar costos. Maximizar ganancias."))+'</p><div class="choices"><button disabled aria-describedby="meal-objection">'+esc(L("Feed them enough","Darles comida suficiente"))+'</button><small id="meal-objection" class="blocked-reply">'+esc(L("But the budget! Then they wouldn't buy commissary…","¡Pero el presupuesto! Entonces no comprarían en el economato…"))+'</small><button class="primary" data-action="meal-done">'+esc(L("Continue","Continuar"))+'</button></div></div>');
}
function clubProtected(id){
 const n=D.extras.find(n=>n.id===id);if(!n)return;
 const html='<div class="body"><div class="eyebrow">'+esc(L("THE CLUB","EL CLUB"))+'</div><h2>'+esc(T(n.name))+' · LLC</h2><div class="exchange-stamp">'+esc(L("ACCESS DENIED","ACCESO DENEGADO"))+'</div><p style="margin-top:12px">'+esc(L("They don't seem like a criminal...","No parecen delincuentes..."))+'</p><button class="primary" data-action="close">'+esc(L("Continue","Continuar"))+'</button></div>';
 openModal({kind:"club-protected",id},html);
}
function jailLedger(){
 let html='<div class="body"><div class="eyebrow">'+esc(L("JAIL LEDGER","REGISTRO DE CÁRCEL"))+'</div><h2>'+esc(L("Where the receipts go","Adónde van los ingresos"))+'</h2>'+jailMeter()+'<div class="rows">';
 for(const n of D.jail.residents){
 const booked=state.jail.reviewed.includes(n.id),released=state.jail.released.includes(n.id);
 html+='<div class="receipt"><b>'+esc(T(n.name))+'</b><p>'+esc(T(n.file))+'</p><small>'+esc(released?L("Released · returned home","En libertad · en casa"):booked?L("On roster","En el registro"):L("Not on roster","Fuera del registro"))+'</small></div>';
 }
 html+='</div><p>'+esc(L("Each story day posts a fictional facility receipt of 5 units per occupied place. 2 of those units are service receipts. The service amount is part of the facility total, not an additional payment. Your personal wallet is separate.","Cada día de historia registra 5 unidades ficticias por plaza ocupada. 2 de esas unidades corresponden a servicios. El importe de servicios forma parte del total de la cárcel, no es un pago adicional. Tu cartera personal es independiente."))+'</p><button class="primary" data-action="close">'+esc(L("Return","Volver"))+'</button></div>';
 openModal({kind:"jail-ledger"},html);
}
function fullJailTransition(){
 const j=jailTotals(),cells=Array.from({length:100},(_,i)=>'<i style="--bed-delay:'+i*12+'ms" class="'+(i<j.people?'filled':'vacant')+'"></i>').join("");
 return '<div class="audit-transition"><div class="audit-transition-step full-jail-celebration"><span class="audit-step-kicker">'+esc(L("CHAPTER COMPLETE","CAPÍTULO COMPLETADO"))+'</span><div class="full-house-stamp">'+esc(L("FULL HOUSE!","¡CÁRCEL LLENA!"))+'</div><div class="celebration-beds" role="img" aria-label="'+j.people+' / 100">'+cells+'</div><div class="auditor-full-summary"><div><strong>'+j.people+' / 100</strong><small>'+esc(L("Beds occupied","Camas ocupadas"))+'</small></div><div><strong>'+formatGame(j.perDay)+'</strong><small>'+esc(L("Game units / day","Unidades del juego / día"))+'</small></div></div></div><div class="audit-transition-arrow" aria-hidden="true">→</div><div class="audit-transition-step audit-arrival"><span class="audit-step-kicker">'+esc(L("BUT WAIT...","PERO ESPERA..."))+'</span><div class="audit-folder"><span>'+esc(L("AUDIT","AUDITORÍA"))+'</span><i></i><i></i><i></i></div><h3>'+esc(L("Where did the public money go?","¿Adónde fue el dinero público?"))+'</h3><p>'+esc(L("Check the accounts. Review controls and compliance. Report findings.","Revisar las cuentas. Examinar los controles y el cumplimiento. Informar hallazgos."))+'</p></div><div class="audit-transition-arrow" aria-hidden="true">→</div><div class="audit-transition-step audit-twist"><span class="audit-step-kicker">'+esc(L("THE CLUB'S IDEA","LA IDEA DEL CLUB"))+'</span><div class="audit-role-swap"><span class="audit-role-hat">★</span><i>→</i><span class="audit-role-clip">▤</span></div><h3>'+esc(L("Same jail. New job.","La misma cárcel. Nuevo cargo."))+'</h3><p>'+esc(L("The sheriff becomes the reviewer of his former administration. Independent oversight matters.","El sheriff pasa a revisar su antigua administración. La supervisión independiente importa."))+'</p></div></div>';
}
function auditPurpose(){
 return '<section class="audit-purpose"><h3>'+esc(L("Who checks the books?","¿Quién revisa las cuentas?"))+'</h3><div class="audit-purpose-flow"><div><b>'+esc(L("Public funds","Fondos públicos"))+'</b><small>'+esc(L("Financial records","Registros financieros"))+'</small></div><i>→</i><div><b>'+esc(L("Independent review","Revisión independiente"))+'</b><small>'+esc(L("Accuracy · controls · compliance","Exactitud · controles · cumplimiento"))+'</small></div><i>→</i><div><b>'+esc(L("Audit report","Informe de auditoría"))+'</b><small>'+esc(L("Findings and opinion","Hallazgos y opinión"))+'</small></div></div><p class="audit-conflict">'+esc(L("Your old accounts. Your new audit. A conflict of interest.","Tus antiguas cuentas. Tu nueva auditoría. Un conflicto de interés."))+'</p><details class="audit-real-note"><summary>'+esc(L("Actual audit responsibilities","Responsabilidades reales de auditoría"))+'</summary><p>'+esc(L("Local financial audits evaluate the reliability of financial statements, and government auditing standards also address material compliance and internal-control findings. The game combines separate offices into a fictional transition.","Las auditorías financieras locales evalúan la fiabilidad de los estados financieros; las normas de auditoría gubernamental también abordan hallazgos materiales de cumplimiento y control interno. El juego combina cargos distintos en una transición ficticia."))+'</p><a href="https://lla.la.gov/resources/local-government-reporting/louisiana-governmental-audit-guide/500-1050-what-is-an-audit" target="_blank" rel="noopener noreferrer">'+esc(L("Louisiana Legislative Auditor: What is an audit?","Auditor Legislativo de Luisiana: ¿Qué es una auditoría?"))+'</a></details></section>';
}
function auditorPromotion(stage="offer"){
 if(state.rank!==1||state.area!=="sheriff"||state.jail.reviewed.length!==4||!state.jail.mealReviewed)return;
 stop();state.pendingPromotion="auditor";save();
 modal={kind:"auditor-promotion",stage:"offer"};
 $("overlay").classList.remove("compact");$("overlay").classList.add("promotion");$("overlay").hidden=false;
 const panel=$("panel"),full=jailTotals().people>=100&&state.jail.paroleRefused;
 panel.innerHTML='<section class="promotion-stage ceremony auditor-ceremony'+(full?' audit-story-ceremony':'')+'"><div class="promotion-art"></div><div class="promotion-shade"></div><div class="promotion-glow"></div><div class="promotion-reveal"><div class="promotion-label">'+esc(L("THE CLUB","EL CLUB"))+'</div><h2>'+esc(full?L("Congratulations! A full jail!","¡Felicidades! ¡La cárcel está llena!"):L("Hey! We’re in trouble!","¡Oye! ¡Estamos en problemas!"))+'</h2>'+(full?fullJailTransition():'<h3>'+esc(L("We need oversight. How would you like to be the auditor?","Necesitamos supervisión. ¿Quieres ser el auditor?"))+'</h3>')+'<div class="promotion-award"><div class="promotion-outfit"><canvas id="promotion-avatar" width="280" height="310"></canvas><small>'+esc(L("NEW UNIFORM","NUEVO UNIFORME"))+'</small></div><div class="badge-tray"><div class="auditor-clipboard" aria-hidden="true"><i></i><b>✓</b><span></span><span></span><span></span></div><span>'+esc(L("AUDITOR","AUDITOR"))+'</span></div></div><button class="primary promotion-return" data-action="auditor-accept">'+esc(L("Become auditor","Convertirse en auditor"))+'</button></div></section>';
 const v=Object.create(G.World.prototype);v.ctx=$("promotion-avatar").getContext("2d");v.zoom=3.55;v.W=280;v.H=310;v.t=0;v.project=()=>({x:140,y:285});v.visible=()=>true;
 v.human({x:0,y:0},true,{...state,rank:2,area:"auditor",moving:false,facing:1});
 attachVoice(modal);panel.scrollTop=0;panel.focus();sound("level");
}
function finishAuditorPromotion(){
 if(state.rank!==1||state.pendingPromotion!=="auditor"||state.jail.reviewed.length!==4)return;
 state.pendingPromotion=null;complete("sheriff","custody-review","auditor");
 toast(L("Audit your old jail!","¡Audita tu antigua cárcel!"));
}
function selfAuditDialog(){
 if(state.jail.auditDodged){auditDialog(2,true);return}
 if(state.jail.auditChoice==="warn"){auditDialog(state.jail.auditWarnings,false);return}
 openModal({kind:"self-audit"},'<div class="body"><h2>'+esc(L("Sheriff Leland Falcon","Sheriff Leland Falcon"))+'</h2><p>'+esc(L("The old accounts are on your desk.","Las antiguas cuentas están en tu escritorio."))+'</p>'+auditPurpose()+'<div class="choices"><button class="primary" data-action="self-audit-choice" data-value="pass">'+esc(L("Pass them","Aprobar"))+'</button><button data-action="self-audit-choice" data-value="warn">'+esc(L("Warn them","Advertir"))+'</button></div></div>');
}
function officePromotion(office){
 if((office==="senator"&&state.rank!==2)||(office==="governor"&&state.rank!==3))return;
 stop();state.pendingPromotion=office;save();modal={kind:"office-promotion",office};
 $("overlay").classList.remove("compact");$("overlay").classList.add("promotion");$("overlay").hidden=false;
 const senator=office==="senator",next=senator?3:4;
 $("panel").innerHTML='<section class="promotion-stage ceremony"><div class="promotion-art"></div><div class="promotion-shade"></div><div class="promotion-glow"></div><div class="promotion-reveal"><div class="promotion-label">LEVEL UP</div><h2>'+esc(senator?L("The companies are growing!","¡Las empresas crecen!"):L("The bills are ready!","¡Los proyectos están listos!"))+'</h2><h3>'+esc(senator?L("Next stop: the State Senate.","Próxima parada: el Senado estatal."):L("One signature away.","Falta una firma."))+'</h3><div class="promotion-outfit"><canvas id="promotion-avatar" width="280" height="310"></canvas><small>'+esc(T(D.ranks[next]))+'</small></div><button class="primary promotion-return" data-action="office-accept">'+esc(senator?L("Become senator","Convertirse en senador"):L("Become governor","Convertirse en gobernador"))+'</button></div></section>';
 const v=Object.create(G.World.prototype);v.ctx=$("promotion-avatar").getContext("2d");v.zoom=3.55;v.W=280;v.H=310;v.t=0;v.project=()=>({x:140,y:285});v.visible=()=>true;v.human({x:0,y:0},true,{...state,rank:next,area:senator?"state":"governor",moving:false,facing:1});attachVoice(modal);sound("level");
}
const legislativeRecords=[
 {id:"sb10",name:"SB 10 · Act 277",en:"Affiliated businesses retain separate legal identities.",es:"Las empresas afiliadas conservan identidades jurídicas separadas.",url:"https://www.legis.la.gov/legis/BillInfo.aspx?i=245723",before:["Shared control may be weighed with other evidence","El control común podía valorarse con otras pruebas"],after:["Shared control alone is insufficient","El control común por sí solo no basta"],mechanism:"entities",note:["Not immunity from liability. Real financial effect is not established by the act.","No es inmunidad frente a responsabilidad. La ley no determina un efecto financiero real."]},
 {id:"hb9",name:"HB 9 · Act 6",en:"Ordinary parole eligibility is restricted for covered offenses from August 1, 2024.",es:"Se restringe la libertad condicional ordinaria para delitos cubiertos desde el 1 de agosto de 2024.",url:"https://www.legis.la.gov/legis/BillInfo.aspx?i=245601",before:["Eligible person may receive a parole hearing","Una persona elegible puede tener audiencia"],after:["Ordinary parole unavailable for covered offenses","Libertad condicional ordinaria no disponible para delitos cubiertos"],mechanism:"parole",note:["Exceptions remain. A hearing never guaranteed release. Longer stays can increase bed-days; actual revenue depends on contracts and capacity.","Hay excepciones. Una audiencia no garantizaba la libertad. Estancias más largas pueden aumentar los días de ocupación; los ingresos dependen de contratos y capacidad."]},
 {id:"hb10",name:"HB 10 · Act 7",en:"Ordinary good-time credits capped at 15% for covered offenses.",es:"Créditos ordinarios por buena conducta limitados al 15% para delitos cubiertos.",url:"https://www.legis.la.gov/legis/BillInfo.aspx?i=245602",before:["Previous credit rules vary by case","Las reglas anteriores varían según el caso"],after:["15% maximum ordinary credit","Crédito ordinario máximo del 15%"],mechanism:"sentence",note:["2024 enacted rule for covered offenses from August 1, 2024. Exclusions and additional program credits matter; this is not a release-date calculator.","Regla promulgada en 2024 para delitos cubiertos desde el 1 de agosto. Hay exclusiones y créditos adicionales; no es una calculadora de fecha de salida."]}
];
function influence(rank=state.rank,signed=state.legislation.signed.length,order=state.legislation.order){return Math.min(100,rank*10+signed*5+(order?5:0));}
function formatGame(n){return Number(n).toLocaleString(state.locale==="es"?"es-MX":"en-US");}
function hqGraphic(rank,llcs,signed,order,mini=false){
 const count=Math.min(8,llcs),towers=[];
 for(let i=0;i<count;i++){
  const row=i<4?0:1,j=i%4,x=76+j*108+(row?35:0),y=195-row*65;
  const floors=2+Math.min(5,Math.floor((rank+i)/2)),h=floors*16,w=43;
  let windows="";
  for(let k=0;k<floors;k++)for(let col=0;col<3;col++)windows+='<rect x="'+(x+6+col*12)+'" y="'+(y-h+8+k*16)+'" width="6" height="7" rx="1" fill="'+(i<signed?"#f8d67f":"#89c8bc")+'" opacity="'+(k%2?.95:.65)+'"/>';
  towers.push('<g class="hq-tower" style="--delay:'+(i*70)+'ms"><path d="M'+(x-12)+' '+(y+1)+' L'+(x+23)+' '+(y-18)+' L'+(x+67)+' '+(y+4)+' L'+(x+31)+' '+(y+23)+' Z" fill="#101f25" opacity=".55"/><path d="M'+x+' '+(y-h)+' l22 -13 l43 0 l-22 13 Z" fill="#8ba59a"/><path d="M'+(x+w)+' '+(y-h)+' l22 -13 v'+h+' l-22 13 Z" fill="#294f52" stroke="#6a948b"/><rect x="'+x+'" y="'+(y-h)+'" width="'+w+'" height="'+h+'" fill="#3f6867" stroke="#a7c7b5"/>'+windows+'<rect x="'+(x+11)+'" y="'+(y-15)+'" width="20" height="15" fill="#253f42"/><text x="'+(x+21)+'" y="'+(y-h-18)+'" text-anchor="middle" fill="#e6ce94" font-size="10">'+(llcs<=8?(i===0?"HQ · 1":"LLC "+(i+1)):(i===0?"HQ":"×"+Math.floor((llcs-count)/Math.max(1,count-1))))+'</text></g>');
 }
 return '<svg class="hq-art'+(mini?' hq-art-mini':'')+'" viewBox="0 0 560 240" aria-label="'+esc(L("Fictional growing company headquarters","Sede empresarial ficticia en crecimiento"))+'" role="img"><defs><linearGradient id="hq-ground" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#284c50"/><stop offset="1" stop-color="#172b33"/></linearGradient></defs><path d="M30 175 L248 64 L536 159 L315 235 Z" fill="url(#hq-ground)" stroke="#547f76" stroke-width="1.5"/><path d="M79 190 L304 88 M170 216 L391 105 M240 220 L458 129 M86 148 L386 217 M149 120 L458 186" fill="none" stroke="#a4baa5" stroke-opacity=".23"/>'+(count?towers.join(""):'<g><rect x="250" y="159" width="46" height="31" fill="#3c5c5d" stroke="#9db5a9"/><path d="M246 159 L273 142 L301 159 Z" fill="#d2b87e"/><text x="273" y="136" fill="#d2b87e" text-anchor="middle" font-size="12">'+esc(L("START","INICIO"))+'</text></g>')+'<text x="26" y="25" font-size="12" fill="#e5d4a4" font-weight="bold">VALE HOLDINGS</text><text x="26" y="42" font-size="10" fill="#91b6b0">'+formatGame(llcs)+' '+esc(L("game LLCs","LLC del juego"))+' · '+influence(rank,signed,order)+'/100</text></svg>';
}
function hqMetrics(rank=state.rank,llcs=state.llcs,receipts=jailTotals().company,signed=state.legislation.signed.length,order=state.legislation.order){
 return '<div class="hq-metrics"><div><span>'+esc(L("Game LLCs","LLC del juego"))+'</span><b>'+formatGame(llcs)+'</b></div><div><span>'+esc(L("Influence (game)","Influencia (juego)"))+'</span><b>'+influence(rank,signed,order)+'/100</b></div><div><span>'+esc(L("Company receipts · units","Ingresos empresa · unidades"))+'</span><b>'+formatGame(receipts)+'</b></div></div>';
}
function refreshHQ(){
 let button=$("hq-btn");
 if(!button){button=document.createElement("button");button.id="hq-btn";button.className="hq-hud-button";button.type="button";button.addEventListener("click",()=>{if(started&&!modal&&!sceneLocked())hqDialog();});$("level-caption").after(button);}
 button.hidden=!started||state.rank===0;
 button.innerHTML='<span class="hq-mini-buildings" aria-hidden="true">'+Array.from({length:Math.min(8,state.llcs)},(_,i)=>'<i style="--h:'+(8+((i+state.rank)%4)*4)+'px"></i>').join("")+'</span><span>'+esc(L("LLC base","Base LLC"))+'</span>';
 button.title=L("Open your company headquarters","Abrir la sede empresarial");
}
function hqDialog(){
 openModal({kind:"hq"},'<div class="body hq-panel"><div class="eyebrow">'+esc(L("Fictional headquarters","Sede ficticia"))+'</div><h2>'+esc(L("Your LLC empire","Tu imperio de LLC"))+'</h2>'+hqGraphic(state.rank,state.llcs,state.legislation.signed.length,state.legislation.order)+hqMetrics()+(state.rank>=2?capacityStory():"")+'<p class="note">'+esc(L("The buildings and influence meter are story symbols. Receipts are the actual simulated ledger, not real officials’ earnings.","Los edificios y la influencia son símbolos narrativos. Los ingresos son el registro simulado, no ganancias de funcionarios reales."))+'</p><button class="primary" data-action="close">'+esc(L("Return","Volver"))+'</button></div>');
}
const officePowers=[
 ["Start as an outsider.","Comienzas fuera del poder."],
 ["Local office: administer the jail and its public budget.","Cargo local: administrar la cárcel y su presupuesto público."],
 ["Oversight: review the records of the facility you previously administered.","Supervisión: revisar los registros del centro que administrabas."],
 ["State Senate: debate and vote on bills. They do not become law just because you advance them.","Senado estatal: debatir y votar proyectos. No se convierten en ley solo por impulsarlos."],
 ["Governor: sign or veto legislation and issue executive orders within legal authority.","Gobernador: firmar o vetar leyes y emitir órdenes ejecutivas dentro de su autoridad legal."],
 ["U.S. Senate: debate and vote on federal legislation and appropriations.","Senado federal: debatir y votar leyes y asignaciones presupuestarias."],
 ["Presidency: direct the executive branch and sign or veto federal legislation.","Presidencia: dirigir el poder ejecutivo y firmar o vetar leyes federales."],
 ["Campaign complete. Review the case records.","Campaña completa. Revisa los expedientes."]
];
const crestThemes=["#a4aaa8","#cfa66d","#83a8c3","#69c7a1","#a58cde","#e5c66e","#ffba68","#8dc7e8","#e9cf7c"];
const crestMarks=["•","★","▤","◆","✦","✧","✪","◇","✪"];
function refreshRankCrest(){
 const id=$("identity");id.dataset.rank=String(state.rank);id.style.setProperty("--rank-accent",crestThemes[state.rank]||crestThemes[8]);
 let banner=$("role-crest");
 if(!banner){banner=document.createElement("div");banner.id="role-crest";banner.className="role-crest";id.prepend(banner);}
 banner.innerHTML='<span class="crest-symbol" aria-hidden="true">'+crestMarks[state.rank]+'</span><strong>'+esc(T(D.ranks[state.rank]))+'</strong><span class="crest-level">'+esc(L("LEVEL","NIVEL"))+' '+state.rank+'</span>';
 id.classList.toggle("rank-ascendant",state.rank>=4);
}
function powerHero(rank){
 const accent=crestThemes[rank];
 return '<div class="power-hero" style="--power-accent:'+accent+'"><div class="power-orbit"></div><div class="power-rays"></div><div class="power-burst"></div><canvas id="power-avatar" width="160" height="164" aria-label="'+esc(L("Character in new office outfit","Personaje con nuevo atuendo"))+'"></canvas><div class="power-rank-label"><span>'+crestMarks[rank]+'</span> '+esc(T(D.ranks[rank]))+'</div><span class="power-level">LEVEL '+rank+'</span></div>';
}
function drawPowerHero(){
 const canvas=$("power-avatar");if(!canvas)return;
 const v=Object.create(G.World.prototype);v.ctx=canvas.getContext("2d");v.zoom=1.85;v.t=0;v.W=160;v.H=164;v.visible=()=>true;v.project=()=>({x:80,y:149});v.human({x:0,y:0},true,{...state,area:"council",moving:false,facing:1});
}
function capacityStory(brief=false){
 const j=jailTotals(),cap=100,people=Math.min(cap,j.people),rate=D.jail.dailyReceipt,service=D.jail.serviceReceipt;
 const bedGrid=Array.from({length:cap},(_,i)=>'<i class="'+(i<people?'filled':'vacant')+'"></i>').join("");
 return '<section class="capacity-story'+(brief?' compact-capacity':'')+'"><div class="capacity-title"><strong>'+esc(L("The capacity ceiling","El límite de capacidad"))+'</strong><span>'+people+' / '+cap+'</span></div><div class="capacity-beds" role="img" aria-label="'+people+' / '+cap+'">'+bedGrid+'</div><div class="capacity-grid"><div><small>'+esc(L("Facility receipts per day · game","Ingresos diarios de cárcel · juego"))+'</small><b>'+formatGame(j.perDay)+' / '+formatGame(cap*rate)+'</b></div><div><small>'+esc(L("Company services included per day","Servicios de empresa incluidos por día"))+'</small><b>'+formatGame(people*service)+'</b></div><div><small>'+esc(L("Company receipts accumulated","Ingresos acumulados de empresa"))+'</small><b>'+formatGame(j.company)+'</b></div></div><div class="capacity-limit"><i></i><b>'+esc(L("100 beds is a hard limit.","100 camas es un límite fijo."))+'</b></div><p>'+esc(L("Fixed capacity. Receipts depend on occupied days and contract terms.","Capacidad fija. Los ingresos dependen de los días de ocupación y del contrato."))+'</p></section>';
}
function senateRisk(){
 return '<div class="senate-risk"><div class="risk-title"><b>!</b><strong>'+esc(L("OH NO! A court challenge!","¡OH NO! ¡Una demanda!"))+'</strong></div><div class="risk-entities">'+Array.from({length:Math.min(8,state.llcs)},(_,i)=>'<span>LLC '+(i+1)+'</span>').join("")+'</div><div class="risk-brace">'+esc(L("Could a court treat these as one enterprise?","¿Podría un tribunal tratarlas como una sola empresa?"))+'</div><p>'+esc(L("Shared liability is the risk. Fictional court challenge.","El riesgo es la responsabilidad compartida. Demanda ficticia."))+'</p><small>'+esc(L("2020: HB 313 vetoed. 2024: SB 10 returns as Act 277.","2020: veto a HB 313. 2024: SB 10 se convierte en Ley 277."))+'</small></div>';
}
function growthDialog(){
 const g=state.pendingGrowth;if(!g||g.rank!==state.rank)return;
 const signed=state.legislation.signed.length,order=state.legislation.order,prior=state.rank-1,now=jailTotals().company,p0=influence(prior,signed,order),p1=influence(state.rank,signed,order);
 const stats=[[L("Game LLCs","LLC del juego"),g.beforeCompanies,state.llcs],[L("Influence (game)","Influencia (juego)"),p0,p1],[L("Company receipts · units","Ingresos empresa · unidades"),g.beforeReceipts,now]];
 const compare=stats.map(([label,a,b])=>'<div class="hq-growth-stat"><span>'+esc(label)+'</span><div><b>'+formatGame(a)+'</b><span class="hq-arrow">→</span><b>'+formatGame(b)+'</b></div><div class="hq-track"><i style="width:'+Math.max(0,Math.min(100,(b?100*a/b:0)))+'%"></i><i class="hq-new" style="width:'+Math.max(0,Math.min(100,(b?100*(b-a)/b:0)))+'%"></i></div></div>').join("");
 openModal({kind:"growth"},'<div class="body hq-cutscene"><div class="eyebrow">'+esc(L("Promotion · LLC headquarters","Ascenso · sede LLC"))+'</div><h2>'+esc(T(D.ranks[state.rank]))+'</h2>'+powerHero(state.rank)+(state.rank>=2?capacityStory():"")+(state.rank===3?senateRisk():"")+'<div class="hq-before-after"><section><small>'+esc(L("Before","Antes"))+'</small>'+hqGraphic(prior,g.beforeCompanies,signed,order)+'</section><section><small>'+esc(L("After","Después"))+'</small>'+hqGraphic(state.rank,state.llcs,signed,order)+'</section></div><div class="hq-growth-stats">'+compare+'</div><p class="note">'+esc(L("Fictional ledger · real legal records","Registro ficticio · leyes reales"))+'</p><button class="primary" data-action="growth-done">'+esc(L("Continue","Continuar"))+'</button></div>');
 drawPowerHero();
}
function billMechanism(r){
 let diagram="";
 if(r.mechanism==="entities")diagram='<div class="bill-history"><span>2020 · HB 313</span><b>'+esc(L("VETOED","VETADO"))+'</b><span>2024 · SB 10</span><b>'+esc(L("ACT 277","LEY 277"))+'</b></div><div class="bill-entity"><span>'+esc(L("Shared control","Control común"))+'</span><i></i><div><b>LLC A</b><b>LLC B</b></div><small>'+esc(L("Common control alone is not enough to merge liability","El control común por sí solo no basta para unir responsabilidad"))+'</small></div>';
 if(r.mechanism==="parole")diagram='<div class="bill-path"><span>'+esc(L("Sentence","Condena"))+'</span><i>→</i><span>'+esc(L("Parole eligibility","Elegibilidad"))+'</span><i>→</i><span class="bill-blocked">'+esc(L("Restricted","Restringida"))+'</span></div>';
 if(r.mechanism==="sentence")diagram='<div class="bill-duration"><div><i style="width:85%"></i><b style="width:15%"></b></div><small>'+esc(L("85% sentence / 15% maximum ordinary credit","85% condena / 15% crédito ordinario máximo"))+'</small></div>';
 return '<div class="bill-comparison"><div><small>'+esc(L("Before","Antes"))+'</small><p>'+esc(L(...r.before))+'</p></div><i>→</i><div><small>'+esc(L("2024 change","Cambio de 2024"))+'</small><p>'+esc(L(...r.after))+'</p></div></div>'+diagram;
}
function billContext(r){
 const p=r.id==="sb10"?L("Different companies. Same owner.","Distintas empresas. Mismo dueño."):r.id==="hb9"?L("Parole: a person goes home.","Libertad condicional: una persona vuelve a casa."):L("Good behavior can shorten a sentence.","La buena conducta puede reducir una condena.");
 const consequence=r.id==="sb10"?L("Affiliated companies face a narrower basis for shared liability.","Las empresas afiliadas tienen una base más estrecha de responsabilidad compartida."):r.id==="hb9"?L("Fewer opportunities for parole can mean longer detention. Per-day contracts create a conflict of incentives.","Menos oportunidades de libertad condicional pueden prolongar la detención. Los contratos por día crean un conflicto de incentivos."):L("Less ordinary good-time credit can mean more time in custody.","Menos créditos ordinarios pueden significar más tiempo de detención.");
 let visual="";
 if(r.id==="hb9"){
  const before=Array.from({length:10},()=>'<i></i>').join(""),after=Array.from({length:10},(_,n)=>'<i'+(n===9?' class="open-bed"':'')+'></i>').join("");
  visual='<div class="release-story" aria-label="'+esc(L("Illustration: one resident leaves custody","Ilustración: una persona sale de detención"))+'"><div><b>'+esc(L("In custody","En custodia"))+'</b><div class="release-bed-row">'+before+'</div></div><span aria-hidden="true">→</span><div><b>'+esc(L("Released","En libertad"))+'</b><div class="release-bed-row">'+after+'</div><small>'+esc(L("A paid bed-day can end.","Puede terminar un día de ocupación pagado."))+'</small></div></div>';
 }
 return '<section class="bill-context"><b>'+esc(p)+'</b>'+visual+'<p>'+esc(consequence)+'</p></section>';
}
function legislationDialog(){
 const senate=state.rank===3&&state.area==="state",gov=state.rank===4&&state.area==="governor";if(!senate&&!gov)return;
 const queue=senate?state.legislation.pushed:state.legislation.signed,record=legislativeRecords.find(r=>!queue.includes(r.id));
 if(!record&&senate){officePromotion("governor");return;}
 let html='<div class="body bill-panel short-policy">';
 if(record){
  const signed=state.legislation.signed.length,score=influence(),future=influence(state.rank,signed+1,state.legislation.order);
  html+='<div class="eyebrow">'+esc(senate?L("State Senate","Senado estatal"):L("Governor · ready to sign","Gobernador · listo para firmar"))+' · '+(queue.length+1)+'/3</div><h2>'+esc(record.name)+'</h2>'+billContext(record)+billMechanism(record);
  html+='<div class="bill-hq">'+hqGraphic(state.rank,state.llcs,signed,state.legislation.order,true)+'<div><small>'+esc(L("Influence · fictional","Influencia · ficticia"))+'</small><b>'+score+' → '+future+'</b><div class="hq-track"><i style="width:'+score+'%"></i><i class="hq-new" style="width:'+(future-score)+'%"></i></div><small>'+esc(senate?L("Pending signature","Pendiente de firma"):L("Upon enactment","Al promulgarse"))+'</small></div></div>';
  html+='<button class="primary" data-action="legislation-next" data-value="'+record.id+'">'+esc(senate?L("Advance the bill","Impulsar el proyecto"):L("Sign the bill","Firmar el proyecto"))+'</button>';
  html+='<details class="evidence-hint"><summary>'+esc(L("Real legislative record · scope and exceptions","Expediente legislativo real · alcance y excepciones"))+'</summary><p>'+esc(L(record.en,record.es))+'</p><p>'+esc(L(...record.note))+'</p><a href="'+esc(record.url)+'" target="_blank" rel="noopener noreferrer">'+esc(L("Read bill history","Leer historial"))+'</a>';
  if(record.id==="sb10")html+='<p class="legal-source-pair"><a target="_blank" rel="noopener noreferrer" href="https://gov.louisiana.gov/assets/docs/Vetos-Regular/Veto-HB-313.pdf">2020 · HB 313 veto</a> · <a target="_blank" rel="noopener noreferrer" href="https://www.legis.la.gov/legis/ViewDocument.aspx?d=1380724">2024 · Act 277</a></p>';
  html+='</details>';
 }else if(!state.legislation.order){
  html+='<h2>Operation GEAUX</h2><p>'+esc(L("State and federal immigration enforcement connect.","Se conectan las autoridades migratorias estatales y federales."))+'</p><div class="bill-path"><span>'+esc(L("Louisiana","Luisiana"))+'</span><i>→</i><span>'+esc(L("Federal agencies","Agencias federales"))+'</span><i>→</i><span>'+esc(L("Coordination","Coordinación"))+'</span></div><button class="primary" data-action="legislation-order">'+esc(L("Sign executive order","Firmar orden ejecutiva"))+'</button><details class="evidence-hint"><summary>'+esc(L("Read the real order","Leer la orden real"))+'</summary><a href="https://gov.louisiana.gov/assets/ExecutiveOrders/2025/JML-Exective-Order-25-060.pdf" target="_blank" rel="noopener noreferrer">JML 25-060</a></details>';
 }else{html+='<h2>'+esc(L("State laws signed. What about federal money?","Leyes estatales firmadas. ¿Y los fondos federales?"))+'</h2>'+capacityStory(true)+hqMetrics()+'<button class="primary" data-action="legislation-done">'+esc(L("U.S. Senate","Senado federal"))+'</button>';}
 html+='</div>';openModal({kind:"legislation"},html);
}
const iceHistory=[
 {date:"JAN 25, 2017",esDate:"25 ENE 2017",title:["Federal policy","Política federal"],detail:["Executive Order 13767 directs expanded federal detention resources.","La Orden Ejecutiva 13767 dispone ampliar los recursos federales de detención."],source:"https://www.govinfo.gov/content/pkg/FR-2017-01-30/html/2017-02095.htm",label:"EO 13767"},
 {date:"2017",esDate:"2017",title:["Louisiana reforms","Reformas de Luisiana"],detail:["Justice reinvestment reduces state incarceration. Reporting later describes spare prison capacity becoming ICE detention space.","Las reformas reducen el encarcelamiento estatal. Reportajes posteriores describen el uso de plazas vacantes para detención de ICE."],source:"https://www.pew.org/en/research-and-analysis/issue-briefs/2018/03/louisianas-2017-criminal-justice-reforms",label:"2017 reforms",more:"https://www.ap.org/news-highlights/best-of-the-week/2019/louisiana-becomes-new-hub-in-immigration-detention-under-trump/"},
 {date:"JUN–JUL 2019",esDate:"JUN–JUL 2019",title:["Catahoula agreement","Acuerdo de Catahoula"],detail:["ICE agreement dated June 13. The facility's first ICE detainees arrived July 1, according to its August 2019 inspection.","Acuerdo de ICE del 13 de junio. Las primeras personas detenidas por ICE llegaron el 1 de julio, según la inspección de agosto de 2019."],source:"https://www.ice.gov/doclib/foia/detFacContracts/70CDCR19DIG000014_P00001_CatahoulaParish_HarrisonburgLA.pdf#page=5",label:"IGSA 70CDCR19DIG000014",more:"https://www.ice.gov/doclib/facilityInspections/catahoulaLA_CL_08-22-2019.pdf#page=2"},
 {date:"JAN 20, 2025",esDate:"20 ENE 2025",title:["Renewed detention directive","Nueva directriz de detención"],detail:["Executive Order 14159, section 10, directs DHS to use lawful resources and contracts for detention capacity.","La Orden Ejecutiva 14159, sección 10, ordena al DHS usar recursos y contratos autorizados para capacidad de detención."],source:"https://www.whitehouse.gov/presidential-actions/2025/01/protecting-the-american-people-against-invasion/",label:"EO 14159 · §10"},
 {date:"JAN 29, 2025",esDate:"29 ENE 2025",title:["Laken Riley Act","Ley Laken Riley"],detail:["Congress expands mandatory detention for specified categories; the President signs the law.","El Congreso amplía la detención obligatoria para categorías determinadas; el presidente firma la ley."],source:"https://www.whitehouse.gov/presidential-actions/2025/01/president-donald-j-trump-signed-s-5-into-law/",label:"P.L. 119-1"},
 {date:"JUL 1–4, 2025",esDate:"1–4 JUL 2025",title:["Congress provides funding","El Congreso asigna fondos"],detail:["The Senate passes H.R. 1 on July 1. Signed July 4, it provides $45 billion for ICE detention capacity through FY 2029.","El Senado aprueba H.R. 1 el 1 de julio. Firmada el 4 de julio, asigna 45.000 millones de dólares a capacidad de detención de ICE hasta el año fiscal 2029."],source:"https://www.gao.gov/products/gao-27-108665",label:"P.L. 119-21 · §90003",more:"https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00372.htm"},
 {date:"2025–2026",esDate:"2025–2026",title:["Expansion continues","Continúa la expansión"],detail:["DHS and Louisiana announce Camp 57 at Angola in September 2025. It is a separate facility, not Catahoula.","DHS y Luisiana anuncian Camp 57 en Angola en septiembre de 2025. Es un centro distinto de Catahoula."],source:"https://gov.louisiana.gov/news/4950",label:"Louisiana Lockup"}
];
function evidenceLink(url,label){return '<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(label)+'</a>';}
function federalFunding(){
 return '<section class="federal-funding"><div class="funding-number"><b>$45,000,000,000</b><span>'+esc(L("Federal detention capacity appropriation · through FY 2029","Asignación federal para capacidad de detención · hasta 2029"))+'</span></div><div class="vote-graphic"><div><b>50</b><small>'+esc(L("Yes","Sí"))+'</small></div><div><b>50</b><small>'+esc(L("No","No"))+'</small></div></div><p>'+esc(L("July 1, 2025: the vice president broke the tie in favor of H.R. 1. The vote concerned the whole bill. Signed July 4.","1 de julio de 2025: el vicepresidente desempató a favor de H.R. 1. La votación fue sobre todo el proyecto. Firmado el 4 de julio."))+'</p><div class="evidence-links">'+evidenceLink("https://www.senate.gov/legislative/LIS/roll_call_votes/vote1191/vote_119_1_00372.htm","Senate roll call 372")+' · '+evidenceLink("https://www.gao.gov/products/gao-27-108665","GAO-27-108665")+'</div></section>';
}
function presidencyDialog(step=state.presidencyStep){
 if(state.rank!==6)return;
 step=Math.max(0,Math.min(2,Number(step)||0));
 const replay=!!state.completed.president;
 if(!replay){if(state.area!=="president")return;state.presidencyStep=step;save();}
 const timeline=iceHistory.map((v,i)=>'<div class="ice-event"><span class="ice-number">'+(i+1)+'</span><section><small>'+esc(L(v.date,v.esDate))+'</small><b>'+esc(L(...v.title))+'</b><p>'+esc(L(...v.detail))+'</p>'+evidenceLink(v.source,v.label)+(v.more?' · '+evidenceLink(v.more,L("Additional record","Otro documento")):'')+'</section></div>').join("");
 const card=(date,title,body,link,label)=>'<article class="document-card"><small>'+esc(date)+'</small><h3>'+esc(title)+'</h3><p>'+esc(body)+'</p>'+evidenceLink(link,label)+'</article>';
 const graph=(label,a,b)=>'<div class="national-chart"><h3>'+esc(label)+'</h3><div class="ice-bar-row"><span>'+esc(L("Jan 20, 2025","20 ene 2025"))+'</span><div class="ice-bar"><i style="width:'+Math.round(a/b*100)+'%"></i></div><b>'+formatGame(a)+'</b></div><div class="ice-bar-row"><span>'+esc(L("Apr 1, 2026","1 abr 2026"))+'</span><div class="ice-bar"><i style="width:100%"></i></div><b>'+formatGame(b)+'</b></div><small>'+esc(L("National ICE data reported by GAO, June 9, 2026.","Datos nacionales de ICE publicados por GAO, 9 de junio de 2026."))+'</small></div>';
 const flow=(nodes)=>'<div class="money-flow">'+nodes.map((n,i)=>'<div class="money-node"><small>'+esc(n[0])+'</small><b>'+esc(n[1])+'</b><span>'+esc(n[2])+'</span></div>'+(i<nodes.length-1?'<i class="flow-arrow" aria-hidden="true">→</i>':'')).join("")+'</div>';
 let html='<div class="body ice-chapter finale-chapter"><div class="eyebrow">'+esc(L("Presidency · final chapter","Presidencia · capítulo final"))+' · '+(step+1)+' / 3</div>';
 if(step===0){
  html+='<h2>'+esc(L("From one jail to a national network","De una cárcel a una red nacional"))+'</h2>'+capacityStory(true);
  html+=flow([[L("Local system","Sistema local"),L("Existing prison space","Espacio penitenciario"),L("Louisiana","Luisiana")],[L("Federal agency","Agencia federal"),"ICE",L("Detention agreements","Acuerdos de detención")],[L("Facility","Centro"),L("Catahoula","Catahoula"),L("2019 contract","Contrato de 2019")]]);
  html+=card("2017–2019",L("The first Louisiana expansion","La primera expansión en Luisiana"),L("After the state prison population declined, ICE began using a network of Louisiana jails to detain migrants. The Associated Press reported this in October 2019.","Tras disminuir la población penitenciaria estatal, ICE empezó a utilizar una red de cárceles de Luisiana para detener migrantes. Associated Press lo documentó en octubre de 2019."),"https://www.ap.org/news-highlights/best-of-the-week/2019/louisiana-becomes-new-hub-in-immigration-detention-under-trump/","AP · Oct. 18, 2019");
  html+=card("2019",L("Catahoula is a documented example","Catahoula es un caso documentado"),L("A 2019 ICE intergovernmental agreement names Catahoula Correctional Center as the facility. The agency's inspection identifies LaSalle Corrections as operator.","Un acuerdo intergubernamental de ICE de 2019 identifica al Centro Correccional Catahoula. La inspección de la agencia identifica a LaSalle Corrections como operador."),"https://www.ice.gov/doclib/foia/detFacContracts/70CDCR19DIG000014_P00001_CatahoulaParish_HarrisonburgLA.pdf","ICE · 70CDCR19DIG000014");
 }else if(step===1){
  html+='<h2>'+esc(L("Federal expansion: orders and funding","Expansión federal: órdenes y fondos"))+'</h2>';
  html+=card("JAN. 20, 2025",L("Executive direction","Directriz ejecutiva"),L("Trump's executive order directs DHS to allocate available legal resources and establish contracts for detention facilities. The stated goal is immigration enforcement.","La orden ejecutiva de Trump indica al DHS asignar recursos legales disponibles y establecer contratos para centros de detención. El objetivo declarado es aplicar las leyes migratorias."),"https://www.whitehouse.gov/presidential-actions/2025/01/protecting-the-american-people-against-invasion/","EO 14159 · §10");
  html+=card("MAY 15, 2025",L("State–federal coordination","Coordinación estatal y federal"),L("Louisiana announced Operation GEAUX as a partnership with federal immigration authorities.","Luisiana anunció Operación GEAUX como colaboración con autoridades federales de inmigración."),"https://gov.louisiana.gov/news/4852","Operation GEAUX");
  html+=federalFunding()+graph(L("Authorized ICE detention facilities","Centros de detención ICE autorizados"),134,239)+graph(L("Average daily ICE detention population","Población diaria promedio en detención ICE"),39314,67204)+'<div class="evidence-links">'+evidenceLink("https://files.gao.gov/reports/GAO-26-108886/index.html","GAO-26-108886 · June 9, 2026")+'</div>';
 }else{
  html+='<h2>'+esc(L("Follow the money","Sigue el dinero"))+'</h2>'+flow([[L("Public money","Dinero público"),"U.S. Treasury",L("Appropriation","Asignación")],[L("Agency","Agencia"),"DHS / ICE",L("Contract funding","Fondos de contratos")],[L("Facility services","Servicios del centro"),L("Providers","Proveedores"),L("Contract receipts","Ingresos de contratos")]]);
  html+=card("2019 · BASILE, LA",L("A company quantified the revenue","Una empresa cuantificó los ingresos"),L("The GEO Group told investors that reactivating its previously idle 1,000-bed South Louisiana center under an ICE agreement was expected to generate about $25 million in additional annual revenue. That was a company forecast, not personal profit.","GEO Group informó a inversionistas que reactivar su centro de 1.000 camas en Luisiana bajo un acuerdo con ICE generaría unos 25 millones de dólares en ingresos anuales adicionales. Era una proyección de empresa, no una ganancia personal."),"https://www.sec.gov/Archives/edgar/data/923796/000119312519138425/d651801d10q.htm","GEO · 2019 Form 10-Q");
  html+='<div class="revenue-document"><small>'+esc(L("Company forecast · not profit","Proyección de empresa · no beneficio neto"))+'</small><b>~$25M</b><span>'+esc(L("additional annualized revenue","ingresos anuales adicionales"))+'</span></div>';
  html+=card("NOV. 19, 2026",L("National detention spending","Gasto nacional en detención"),L("GAO reported about $2.9 billion obligated to detention facilities in the first three quarters of fiscal 2026. Contract revenue, operating expenses and net profit are separate amounts.","GAO informó unos 2.900 millones de dólares comprometidos para centros de detención en los primeros tres trimestres del año fiscal 2026. Ingresos de contratos, gastos y ganancias netas son montos distintos."),"https://files.gao.gov/reports/GAO-27-108665/index.html","GAO-27-108665");
  html+='<div class="money-question"><h3>'+esc(L("Who ultimately receives the money?","¿Quién recibe finalmente el dinero?"))+'</h3><p>'+esc(L("The contracts demonstrate a revenue stream for detention providers. A claim that the president personally receives that money or expanded detention for his own financial benefit requires separate evidence of ownership, payments and motive. The fictional LLC ledger is not that evidence.","Los contratos demuestran un flujo de ingresos para proveedores de detención. Afirmar que el presidente recibe ese dinero personalmente o amplió la detención para su beneficio exige pruebas distintas de propiedad, pagos y motivo. El registro ficticio de LLC no es esa prueba."))+'</p></div><details class="finale-records"><summary>'+esc(L("Open complete dated evidence trail","Abrir cronología documental completa"))+'</summary><div class="ice-timeline">'+timeline+'</div></details>';
 }
 html+='<div class="finale-nav">'+(step>0?'<button data-action="presidency-back">'+esc(L("Back","Atrás"))+'</button>':'')+(step<2?'<button class="primary" data-action="presidency-next">'+esc(L("Continue","Continuar"))+'</button>':'<button class="primary" data-action="presidency-done">'+esc(replay?L("Return to conclusion","Volver a la conclusión"):L("Finish the campaign","Terminar la campaña"))+'</button>')+'</div></div>';
 openModal({kind:"presidency",step},html);
}
function campaignEnd(){
 const j=jailTotals();
 openModal({kind:"campaign-end"},'<div class="body hq-cutscene campaign-finale"><div class="eyebrow">'+esc(L("Campaign complete","Campaña completa"))+'</div><h2>'+esc(L("From one jail to a national system","De una cárcel a un sistema nacional"))+'</h2>'+powerHero(6)+hqGraphic(6,state.llcs,state.legislation.signed.length,state.legislation.order)+hqMetrics()+capacityStory(true)+'<h3 class="trail-title">'+esc(L("The money trail, in the real records","La ruta del dinero, en los documentos reales"))+'</h3><p>'+esc(L("Public funding → contracts → companies. Who benefits, and who checks?","Fondos públicos → contratos → empresas. ¿Quién se beneficia y quién vigila?"))+'</p>'+trailHTML(true)+'<div class="finale-nav"><button data-action="presidency-replay">'+esc(L("Review evidence","Revisar evidencia"))+'</button><button class="primary" data-action="go-town">'+esc(L("Return to district","Volver al distrito"))+'</button></div></div>');
 drawPowerHero();
}
function finishPresidency(){
 if(state.rank!==6)return;
 if(!state.completed.president){
  state.completed.president={choice:"records",at:new Date().toISOString()};
  postJailDay("office:president");
 }
 state.pendingGrowth=null;state.pendingPromotion=null;state.presidencyStep=2;
 refresh();save();campaignEnd();
}
function caseDialog(id){
 const o=D.offices.find(x=>x.id===id),q=D.quests[id];if(!o||!q)return;
 if(id==="sheriff"&&state.rank===1){jailDesk();return}
 if(id==="sheriff"&&state.rank===2&&state.jail.started){selfAuditDialog();return}
 if((id==="state"&&state.rank===3)||(id==="governor"&&state.rank===4)){legislationDialog();return;}
 if(id==="president"&&state.rank===6){if(state.completed.president)campaignEnd();else presidencyDialog();return;}
 if(id==="auditor"&&state.rank===2&&state.jail.started&&!state.jail.auditChoice){
  openModal({kind:"talk"},'<div class="body"><h2>'+esc(L("Same jail. New job.","Misma cárcel. Nuevo cargo."))+'</h2><p>'+esc(L("Your assignment is back at the sheriff station.","Tu misión está en la oficina del sheriff."))+'</p><button data-action="close">'+esc(L("Return","Volver"))+'</button></div>');return;
 }
 if(state.completed[id]){receipt(id,state.completed[id].choice,null);return}
 if(id==="council"){formation(0);return}
 if(id==="auditor"){auditDialog(0,false);return}
 let html=head(o,T(q.title),T(o.name)+" · "+L("CASE FILE","EXPEDIENTE"));
 html+=(id==="senate"?federalFunding(): "")+'<p>'+esc(T(q.intro))+'</p><div class="choices">'+q.options.map((x,i)=>'<button data-action="choose" data-value="'+esc(x.id)+'"><b>'+String.fromCharCode(65+i)+'.</b> '+esc(T(x.label))+'</button>').join("")+'</div><div class="footer"><span class="note">'+esc(L("Fictional encounter • real records follow","Encuentro ficticio • después, documentos reales"))+'</span><button data-action="close">'+esc(L("Not now","Ahora no"))+'</button></div></div>';
 openModal({kind:"case",id},html)
}
function receipt(id,choice,result){
 const o=D.offices.find(x=>x.id===id),q=D.quests[id];if(!o||!q)return;
 const opt=q.options.find(x=>x.id===choice);
 let html=head(o,T(q.title),L("EVIDENCE REVEAL","DOCUMENTO REAL"),opt?.art||o.art);
 let narrative=result||opt?.result;
 if(narrative)html+='<p>'+esc(T(narrative))+'</p>';
 if(id==="senate")html+=federalFunding();
 html+='<div class="receipt"><div class="eyebrow">'+esc(L("WHAT THE RECORD ESTABLISHES","LO QUE ESTABLECE EL DOCUMENTO"))+'</div><p>'+esc(T(q.receipt))+'</p><a href="'+esc(q.source.url)+'" target="_blank" rel="noopener noreferrer">'+esc(T(q.source.label))+' ↗</a></div>';
 html+='<div class="footer"><span class="note">'+esc(L("The company counter is fictional. The case record is separate.","El contador de empresas es ficticio. El documento es independiente."))+'</span>';
 html+=state.completed[id]?'<button class="primary" data-action="close">'+esc(L("Return","Volver"))+'</button>':'<button class="primary" data-action="file">'+esc(L("File case & continue","Archivar y continuar"))+'</button>';html+='</div></div>';
 openModal({kind:"receipt",id,choice,result},html);
}
function sheriffBadge(){
 return '<svg viewBox="0 0 200 200" aria-hidden="true"><defs><linearGradient id="badge-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff5c2"/><stop offset=".30" stop-color="#d9ac4f"/><stop offset=".56" stop-color="#fff0a9"/><stop offset="1" stop-color="#b77f2f"/></linearGradient></defs><path d="M100 7L119 57L173 42L146 91L191 124L135 126L123 182L93 137L43 161L57 108L9 79L65 72Z" fill="url(#badge-gold)" stroke="#795528" stroke-width="5" stroke-linejoin="round"/><path d="M100 18L115 68L160 54L134 93L177 119L128 117L118 167L94 125L53 147L69 103L24 83L74 80Z" fill="none" stroke="#fff0b1" stroke-width="2.4" stroke-linejoin="round"/><circle cx="100" cy="99" r="40" fill="#654b30" stroke="#fff0b8" stroke-width="3"/><circle cx="100" cy="99" r="34" fill="#b58b43" stroke="#362f2b" stroke-width="1.3"/><text x="100" y="93" fill="#1c292c" font-family="Georgia,serif" font-size="18" font-weight="bold" text-anchor="middle">SHERIFF</text><path d="M79 102h42" stroke="#664c2b" stroke-width="1.8"/><text x="100" y="116" fill="#1e3030" font-family="Georgia,serif" font-size="12" font-weight="bold" text-anchor="middle">HARBOR</text></svg>';
}
function promotionPreview(){
 const canvas=$("promotion-avatar");if(!canvas)return;
 const v=Object.create(G.World.prototype);
 v.ctx=canvas.getContext("2d");v.zoom=3.55;v.W=280;v.H=310;v.t=0;
 v.project=()=>({x:140,y:285});v.visible=()=>true;
 v.human({x:0,y:0},true,{...state,rank:1,moving:false,facing:1});
}
function promotionScene(stage,playSound=true,replay=false){
 if(!["sheriff-intro","sheriff-badge"].includes(stage)||(!replay&&(state.rank!==0||state.area!=="council"))||(replay&&state.rank<1))return;
 stop();if(!replay){state.pendingPromotion=stage;save();}
 modal={kind:"promotion",stage,replay};
 $("overlay").classList.remove("compact");$("overlay").classList.add("promotion");$("overlay").hidden=false;
 const invite=stage==="sheriff-intro";
 const panel=$("panel");
 if(invite){
  panel.innerHTML='<section class="promotion-stage invitation"><div class="promotion-art"></div><div class="promotion-shade"></div><div class="promotion-chapter">'+esc(L("CHAPTER 01  ·  WELCOME TO THE CLUB","CAPÍTULO 01  ·  BIENVENIDO AL CLUB"))+'</div><div class="promotion-invite"><span class="promotion-speaker">'+esc(L("THE CITY HALL CLERK","EL SECRETARIO DEL AYUNTAMIENTO"))+'</span><h2>'+esc(L("Well, since you want in…","Bueno, ya que quieres entrar…"))+'</h2><p>'+esc(L("We gotta put you where you’ll do us some good.","Hay que ponerte donde nos seas de utilidad."))+'</p><div class="promotion-actions"><button class="primary" data-action="promotion-next">'+esc(L("Where?","¿Dónde?"))+' <span aria-hidden="true">›</span></button></div></div></section>';
 }else{
  panel.innerHTML='<section class="promotion-stage ceremony"><div class="promotion-art"></div><div class="promotion-shade"></div><div class="promotion-glow"></div><div class="promotion-chapter">'+esc(L("CHAPTER 01  ·  OFFICE UNLOCKED","CAPÍTULO 01  ·  CARGO DESBLOQUEADO"))+'</div><div class="promotion-reveal"><div class="promotion-label">'+esc(L("LEVEL UP","¡NIVEL SUPERADO!"))+'</div><h2>'+esc(L("Congratulations!","¡Felicidades!"))+'</h2><h3>'+esc(L("You’ve been elected sheriff.","¡Has sido elegido sheriff!"))+'</h3><div class="promotion-award"><div class="promotion-outfit"><canvas id="promotion-avatar" width="280" height="310" aria-label="'+esc(L("New sheriff uniform","Nuevo uniforme de sheriff"))+'"></canvas><small>'+esc(L("UNIFORM UNLOCKED","UNIFORME DESBLOQUEADO"))+'</small></div><div class="badge-tray"><div class="badge-halo"></div><div class="award-badge">'+sheriffBadge()+'</div><span>'+esc(L("SHERIFF’S BADGE","PLACA DE SHERIFF"))+'</span></div></div><div class="promotion-stats"><div><small>'+esc(L("NEW OFFICE","NUEVO CARGO"))+'</small><b>'+esc(L("SHERIFF","SHERIFF"))+'</b></div><div><small>LLC</small><b>1</b></div><div><small>'+esc(L("NEW LOCATION","NUEVA UBICACIÓN"))+'</small><b>'+esc(L("SHERIFF’S OFFICE","OFICINA DEL SHERIFF"))+'</b></div></div><button class="primary promotion-return" data-action="promotion-finish">'+esc((replay?L("Return to game","Volver al juego"):L("Take the badge & return to town","Recibir la placa y volver a la ciudad")))+'</button></div></section>';
  promotionPreview();
 }
 panel.scrollTop=0;panel.focus();
 attachVoice(modal);if(playSound)sound(invite?"tap":"level");
}
function claimSheriffBadge(){
 if(modal?.kind!=="promotion"||modal.stage!=="sheriff-badge"||modal.claiming)return;
 modal.claiming=true;
 const replay=!!modal.replay;
 const completeAward=()=>{if(replay){closeModal();return;}if(state.pendingPromotion==="sheriff-badge"&&state.rank===0)finishSheriffPromotion();};
 const button=$("panel").querySelector('[data-action="promotion-finish"]');
 const badge=$("panel").querySelector(".award-badge"),avatar=$("promotion-avatar");
 if(button){button.disabled=true;button.textContent=L("Badge awarded!","¡Placa entregada!")}
 if(!badge||!avatar||window.matchMedia("(prefers-reduced-motion: reduce)").matches||!Element.prototype.animate){completeAward();return}
 const a=badge.getBoundingClientRect(),b=avatar.getBoundingClientRect();
 const targetX=b.left+b.width*115.15/280,targetY=b.top+b.height*153.65/310;
 const clone=badge.cloneNode(true);clone.classList.add("badge-flight");
 Object.assign(clone.style,{left:a.left+"px",top:a.top+"px",width:a.width+"px",height:a.height+"px"});
 document.body.appendChild(clone);badge.style.opacity="0";
 const finish=()=>{clone.remove();completeAward()};
 const anim=clone.animate([{transform:"translate(0px,0px) scale(1)",opacity:1},{transform:"translate("+(targetX-a.left-a.width/2)+"px,"+(targetY-a.top-a.height/2)+"px) scale(.09)",opacity:1}],{duration:660,easing:"cubic-bezier(.22,.74,.28,1)",fill:"forwards"});
 anim.onfinish=finish;anim.oncancel=finish;
}
function finishSheriffPromotion(){
 if(state.rank!==0||state.pendingPromotion!=="sheriff-badge")return;
 const city=D.offices.find(o=>o.id==="council");
 state.pendingPromotion=null;
 state.exchangeAttempt=true;
 // Return outside City Hall, not to an invisible room transition.
 state.area="town";state.x=city.door.x;state.y=city.door.y+.55;
 if(!G.passable("town",state.x,state.y)){state.x=city.door.x;state.y=city.door.y}
 world.resetCamera(state,"town");
 complete("council","hat");
 toast(L("Congratulations! You’ve been elected sheriff. Go around and see what you can do with your newfound powers!","¡Felicidades! Has sido elegido sheriff. ¡Sal y descubre lo que puedes hacer con tus nuevos poderes!"));
}

function complete(id,choice,arrival){
 const o=D.offices.find(x=>x.id===id);
 if(id==="president"||state.completed[id]||!o||o.rank!==state.rank){closeModal();return}
 const beforeCompanies=state.llcs,beforeReceipts=jailTotals().company;
 state.completed[id]={choice,at:new Date().toISOString()};if(id!=="council")postJailDay("office:"+id);state.rank++;state.llcs=o.next;
 closeModal();
 if(arrival){const p=G.dims(arrival).spawn;state.area=arrival;state.x=p.x;state.y=p.y;world.resetCamera(state,arrival);}
 state.pendingGrowth={rank:state.rank,beforeCompanies,beforeReceipts};
 refresh();save();sound("level");growthDialog();
}
function auditDialog(count=0,dodged=false){
 count=Math.max(0,Math.min(2,count));state.jail.auditWarnings=count;state.jail.auditDodged=!!dodged;save();
 let html='<div class="body"><h2>'+esc(L("Warnings","Advertencias"))+' '+count+' / 2</h2>';
 if(dodged)html+='<p>'+esc(L("No third warning in the reviewed record.","No consta una tercera advertencia."))+'</p><button disabled id="warning-btn">'+esc(L("Third warning","Tercera advertencia"))+'</button>';
 else html+='<div class="audit-field" id="audit-field"><button class="primary" id="warning-btn" data-action="warn">'+esc(L("Warn them","Advertir"))+'</button></div>';
 html+='<button class="'+(dodged?"primary":"")+'" data-action="audit-record">'+esc(L("Pass them","Aprobar"))+'</button></div>';
 openModal({kind:"audit",id:"auditor",count,dodged},html);
 if(count===2&&!dodged){const btn=$("warning-btn");let armed=false;setTimeout(()=>{armed=true},300);btn.addEventListener("pointerenter",()=>{if(armed&&modal?.kind==="audit"&&modal.count===2){btn.style.left="12%";btn.style.top="18%";sound("dodge");setTimeout(()=>{if(modal?.kind==="audit"&&modal.count===2&&!modal.dodged)auditDialog(2,true)},400);}});}
}

function journal(){
 let html='<div class="body"><div class="eyebrow">'+esc(L("CASE LEDGER","REGISTRO DE EXPEDIENTES"))+'</div><h2>'+esc(L("Your investigation","Tu investigación"))+'</h2><p>'+esc(L("Completed cases stay in the journal. Reopen their evidence without changing progress.","Los expedientes completados se guardan aquí. Vuelve a abrir sus pruebas sin cambiar tu progreso."))+'</p><div class="rows">';
 for(const o of D.offices){
  const done=!!state.completed[o.id],available=o.rank<=state.rank;
  html+='<button class="rowbtn" data-action="'+(done?"journal-case":"journal-route")+'" data-value="'+o.id+'" '+(!available?"disabled":"")+'><span><b>'+esc(T(o.name))+'</b> · '+esc(T(D.quests[o.id].name))+'</span><span>'+esc(done?L("FILED","ARCHIVADO"):available?L("OPEN","ABIERTO"):L("LOCKED","CERRADO"))+'</span></button>';
 }
 html+='</div><div class="footer"><span class="note">'+esc(L("7 case files · 7 office locations","7 expedientes · 7 oficinas"))+'</span><button data-action="trail">'+esc(L("Money trail","Ruta del dinero"))+'</button><button data-action="close">'+esc(L("Close","Cerrar"))+'</button></div></div>';
 openModal({kind:"journal"},html)
}
function mapDialog(){
 let html='<div class="body"><div class="eyebrow">'+esc(L("DISTRICT MAP","MAPA DEL DISTRITO"))+'</div><h2>'+esc(L("Choose a destination","Elige un destino"))+'</h2><p>'+esc(L("A route moves your character through the streets. Enter buildings when you arrive.","Una ruta mueve a tu personaje por las calles. Entra en los edificios al llegar."))+'</p><div class="rows">';
 for(const o of D.offices)html+='<button class="rowbtn" data-action="map-route" data-value="'+o.id+'"><span>'+esc(T(o.name))+'</span><span>'+esc(o.rank>state.rank?L("LOCKED","CERRADO"):L("WALK","CAMINAR"))+'</span></button>';
 html+='</div><div class="footer"><span></span><button data-action="close">'+esc(L("Close","Cerrar"))+'</button></div></div>';
 openModal({kind:"map"},html);
}
function routeOffice(id){
 closeModal();if(state.area!=="town"){const t=G.targets(state.area,state).find(x=>x.type==="exit");go(t,t);toast(L("Return to the district first.","Vuelve primero al distrito."));return}
 const t=G.targets("town",state).find(x=>x.id===id&&x.type==="door");if(t)go(t,t)
}
function dossier(){
 const r=ROLES[Math.min(6,state.rank)];
 let portrait=r.portrait?'<img src="assets/portraits/'+esc(r.portrait)+'" alt="'+esc(r.name)+'">':'<div class="dossier-avatar">'+esc(r.initials)+'</div>';
 let html='<div class="body"><div class="eyebrow">'+esc(L("CHARACTER DOSSIER","FICHA DEL PERSONAJE"))+'</div><div class="dossier-person">'+portrait+'<div><h2>'+esc(r.name)+'</h2><p>'+esc(T(r.office))+'</p><p>'+esc(T(r.party))+'</p><a href="'+esc(r.source)+'" target="_blank" rel="noopener noreferrer">'+esc(L("Public reference profile","Perfil público de referencia"))+' ↗</a>'+(r.partySource?' · <a href="'+esc(r.partySource)+'" target="_blank" rel="noopener noreferrer">'+esc(L("Historical party record","Registro histórico de partido"))+' ↗</a>':'')+'</div></div>';
 html+='<p>'+esc(T(r.bio))+'</p><div class="receipt"><div class="eyebrow">'+esc(L("GAME CHARACTER","PERSONAJE DEL JUEGO"))+'</div><p>'+esc(L("Vale · fictional male character · club-selected appearance. The named office reference is a public-record comparison, not a claim that its holder performed the fictional actions.","Vale · personaje ficticio masculino · apariencia impuesta por el club. La referencia del cargo es una comparación documental, no una afirmación de que su titular realizó las acciones ficticias."))+'</p></div>';
 html+='<div class="dossier-grid"><div class="dossier-cell"><small>'+esc(L("Wallet · game coins","Cartera · monedas"))+'</small><b>'+state.coins+'</b></div><div class="dossier-cell"><small>'+esc(L("LLC score · fictional","LLC · contador ficticio"))+'</small><b>'+state.llcs+'</b></div><div class="dossier-cell"><small>'+esc(L("Encounter comparisons","Comparaciones"))+'</small><b>'+state.exchanges+'</b></div></div>';
 if(state.jail.started)html+=jailMeter()+'<p class="note">'+esc(L("Facility and service receipts are modeled game accounts, separate from the wallet.","Los ingresos de cárcel y de servicios son cuentas del juego, independientes de la cartera."))+'</p><button data-action="jail-ledger">'+esc(L("Open jail ledger","Abrir registro de cárcel"))+'</button>';
 else html+='<p class="note">'+esc(L("Game wallet · the jail accounts open in the sheriff chapter.","Cartera del juego · las cuentas de cárcel se abren en el capítulo del sheriff."))+'</p>';
 html+='<div class="receipt"><div class="eyebrow">'+esc(L("RECORDS AND RULES","DOCUMENTOS Y REGLAS"))+'</div><h3>'+esc(T(r.rule))+' · '+esc(T(r.value))+'</h3><p>'+esc(T(r.scope))+'</p><a href="'+esc(r.record||r.source)+'" target="_blank" rel="noopener noreferrer">'+esc(L("Open the original record","Abrir documento original"))+' ↗</a>';
 for(const x of r.extra||[])html+='<h3>'+esc(T(x.label))+'</h3><p>'+esc(T(x.value))+' · <a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer">'+esc(L("Source","Fuente"))+'</a></p>';
 html+='</div><div class="footer"><span class="note">'+esc(L("Case progression and public records are separate.","El progreso y los documentos públicos son independientes."))+'</span><button class="primary" data-action="close">'+esc(L("Return","Volver"))+'</button></div></div>';
 openModal({kind:"dossier"},html);
}
function menu(){
 const html='<div class="body"><div class="eyebrow">GAME OF LOANS</div><h2>'+esc(L("Paused","En pausa"))+'</h2><div class="choices"><button class="primary" data-action="close">'+esc(L("Resume","Continuar"))+'</button>'+(state.rank>=1?'<button data-action="replay-sheriff">'+esc(L("Replay sheriff promotion","Repetir ascenso a sheriff"))+'</button>':'')+'<button data-action="export">'+esc(L("Export save","Exportar partida"))+'</button><button data-action="import">'+esc(L("Load RPG save","Cargar partida RPG"))+'</button><button data-action="sound">'+esc(L("Sound: ","Sonido: "))+esc(state.sound?L("On","Sí"):L("Off","No"))+'</button><button data-action="lang">'+esc(L("Switch to Spanish","Cambiar a inglés"))+'</button><button data-action="title">'+esc(L("Return to title","Volver al inicio"))+'</button></div><div class="footer"><span class="note">'+esc(L("Autosave is enabled. This prototype uses a separate save from the earlier campaign.","Guardado automático. El prototipo usa una partida separada de la campaña anterior."))+'</span></div></div>';
 openModal({kind:"menu"},html)
}
function exportSave(){
 save();let s=copy(state);s.moving=false;const a=document.createElement("a"),url=URL.createObjectURL(new Blob([JSON.stringify(s,null,2)],{type:"application/json"}));
 a.href=url;a.download="game-of-loans-rpg-save.json";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),500);
 toast(L("Save exported","Partida exportada"))
}
$("load-file").addEventListener("change",async(e)=>{
 const f=e.target.files[0];if(!f)return;
 try{if(f.size>100000)throw Error("Too large");begin(readSave(JSON.parse(await f.text())));toast(L("Save loaded","Partida cargada"))}catch(err){toast(L("That is not a compatible RPG save.","No es una partida RPG compatible."))}
 e.target.value="";
});
$("panel").addEventListener("click",e=>{
 const b=e.target.closest("button[data-action]");if(!b||!modal)return;
 const a=b.dataset.action,v=b.dataset.value,m=modal;
 switch(a){
  case "close":if(!sceneLocked()&&m.kind!=="growth")closeModal();break;
  case "growth-done":if(m.kind==="growth"){state.pendingGrowth=null;closeModal();refresh();save();}break;
  case "hq-open":if(m.kind!=="growth")hqDialog();break;
  case "go-town":if(!sceneLocked())exitToTown();break;
  case "recover":recoverPlayer();break;
  case "exchange-attempt":{
   if(m.kind!=="exchange")break;
   if(state.llcs===0){state.exchangeAttempt=true;sound("dodge")}
   else{state.exchangeDemoSeen=true;state.interactions[m.npc]=true;state.exchanges=Object.keys(state.interactions).length;sound("level")}
   refresh();save();exchangeDialog(m.npc,1);break
  }
  case "exchange-cityhall":{closeModal();const t=G.targets("town",state).find(t=>t.id==="council"&&t.type==="door");if(t)go(t,t);break}
  case "formation-next":formation(Math.min(2,m.beat+1));break;
  case "jail-start":
   if(state.rank===1&&state.area==="sheriff"&&m.kind==="jail-desk"){state.jail.started=true;const o=D.offices.find(o=>o.id==="sheriff");closeModal();state.area="town";state.x=o.door.x;state.y=o.door.y+.55;if(!G.passable("town",state.x,state.y)){state.x=o.door.x;state.y=o.door.y}world.resetCamera(state,"town");refresh();save();toast(L("On patrol!","¡De patrulla!"))}break;
  case "custody-file":{
   const id=m.id;if(m.kind!=="custody"||state.rank!==1||!state.jail.started||state.jail.reviewed.includes(id)||!D.jail.residents.some(n=>n.id===id))break;
   state.jail.reviewed.push(id);postJailDay("case:"+id);state.jail.pendingIntake=id;refresh();save();intakeEscort();
   break
  }
  case "count-money":if(m.kind==="custody"||m.kind==="jail-desk")returnToJailForParole();break;
  case "parole-release":processApprovedRelease();break;
  case "parole-refuse":if(m.kind==="parole"&&state.jail.paroleCycles>0&&!state.jail.released.length){state.jail.paroleRefused=true;refresh();save();auditorPromotion("offer");}break;
  case "transfer-record":if(m.kind==="transfer"&&state.rank===1&&state.area==="sheriff"&&!state.jail.imported){state.jail.imported=true;postJailDay("transfer:contract");refresh();save();transferDialog("result")}break;
  case "transfer-done":if(m.kind==="transfer"&&state.jail.imported)mealReview();break;
  case "release-street":if(m.kind==="parole"&&m.stage==="walking")releaseToStreet();break;
  case "return-record":if(m.kind==="return-case"&&state.rank===1&&state.area==="town"&&state.jail.released.includes(D.jail.paroleId)){state.jail.returnScene=true;save();returnEscort();}break;
  case "meal-done":if(m.kind==="meal-review"&&state.rank===1){state.jail.mealMemo=true;state.jail.mealReviewed=true;refresh();save();paroleDialog();}break;
  case "jail-ledger":if(state.rank>=1)jailLedger();break;
  case "auditor-offer":if(m.kind==="jail-desk")auditorPromotion();break;
  case "auditor-accept":if(m.kind==="auditor-promotion")finishAuditorPromotion();break;
  case "self-audit-choice":
   if(state.rank===2&&m.kind==="self-audit"&&["pass","warn"].includes(v)){
    state.jail.auditChoice=v;state.jail.auditFeePosted=true;refresh();save();
    if(v==="warn")auditDialog(state.jail.auditWarnings,state.jail.auditDodged);else officePromotion("senator");
   }break;
  case "audit-warning-log":if(state.rank===2)auditDialog(state.jail.auditWarnings,state.jail.auditDodged);break;
  case "office-accept":
   if(m.kind==="office-promotion"){const office=m.office;state.pendingPromotion=null;
     if(office==="senator"&&state.rank===2){complete("auditor",state.jail.auditChoice||"pass","state");}
     else if(office==="governor"&&state.rank===3){complete("state","advanced-bills","governor");}
   }break;
  case "legislation-next":
   if(m.kind==="legislation"&&legislativeRecords.some(r=>r.id===v)){const q=state.rank===3?state.legislation.pushed:state.rank===4?state.legislation.signed:null;if(q&&!q.includes(v)){q.push(v);refresh();save();legislationDialog();}}break;
  case "legislation-order":if(m.kind==="legislation"&&state.rank===4&&state.legislation.signed.length===3){state.legislation.order=true;refresh();save();legislationDialog();}break;
  case "presidency-next":if(m.kind==="presidency")presidencyDialog(Math.min(2,m.step+1));break;
  case "presidency-back":if(m.kind==="presidency")presidencyDialog(Math.max(0,m.step-1));break;
  case "presidency-done":if(m.kind==="presidency"&&m.step===2&&state.rank===6)finishPresidency();break;
  case "presidency-replay":if(state.completed.president)presidencyDialog(0);break;
  case "legislation-done":if(m.kind==="legislation"&&state.rank===4&&state.legislation.order){complete("governor","signed-bills","senate");}break;
  case "form-llc":{
   if(m.kind!=="formation"||state.rank!==0)break;
   state.exchangeAttempt=true;
   promotionScene("sheriff-intro");
   break
  }
  case "promotion-next":if(m.kind==="promotion"&&m.stage==="sheriff-intro")promotionScene("sheriff-badge",true,!!m.replay);break;
  case "replay-sheriff":if(state.rank>=1)promotionScene("sheriff-intro",true,true);break;
  case "promotion-finish":if(m.kind==="promotion")claimSheriffBadge();break;
  case "choose":{const q=D.quests[m.id];if(q.options.some(x=>x.id===v)){sound();receipt(m.id,v,null)}break}
  case "file":if(m.kind==="receipt"&&m.id!=="president")complete(m.id,m.choice,m.id==="senate"?"president":undefined);break;
  case "warn":if(m.kind==="audit"&&!m.dodged){sound(m.count===2?"dodge":"tap");auditDialog(Math.min(2,m.count+1),m.count===2)}break;
  case "audit-record":if(m.kind==="audit"&&state.rank===2)officePromotion("senator");break;
  case "journal-case":if(v==="president"&&state.completed.president)presidencyDialog(0);else if(state.completed[v])receipt(v,state.completed[v].choice,null);break;
  case "journal-route":case "map-route":routeOffice(v);break;
  case "trail":moneyTrail();break;
  case "suspect-arrest":if(m.kind==="suspect")suspectArrest(v);break;
  case "mat-yes":if(m.kind==="no-beds")matBooked(v);break;
  case "mat-no":if(m.kind==="no-beds")matBooked(v,true);break;
  case "export":exportSave();break;
  case "import":$("load-file").click();break;
  case "sound":state.sound=!state.sound;if(!state.sound){stopVoice();stopSiren();}save();menu();break;
  case "voice-replay":if(state.sound){if(m.kind==="intake-escort")intakeEscort();else playVoice(voicePlan(m));}break;
  case "lang":chooseLang();break;
  case "title":save();closeModal();started=false;$("start").hidden=false;refresh();break;
 }
});
$("overlay").addEventListener("pointerdown",e=>{if(e.target===$("overlay")&&!sceneLocked()&&!["promotion","auditor-promotion","office-promotion","growth"].includes(modal?.kind))closeModal()});
$("continue-btn").addEventListener("click",()=>{const s=loadLocal();if(s)begin(s)});
$("new-btn").addEventListener("click",()=>{if(loadLocal()&&!confirm(L("Start a new RPG game? This replaces its autosave.","¿Empezar una nueva partida? Sustituye el guardado automático.")))return;openCreator()});
$("start-lang").addEventListener("click",chooseLang);$("lang-btn").addEventListener("click",chooseLang);
const HUD_KEY="game-of-loans.hud-min";
function toggleHud(force){const on=typeof force==="boolean"?force:!document.body.classList.contains("hud-min");document.body.classList.toggle("hud-min",on);try{localStorage.setItem(HUD_KEY,on?"1":"0")}catch(e){}const b=$("hud-toggle");if(b)b.innerHTML=esc(on?L("Show panels","Mostrar paneles"):L("Hide panels","Ocultar paneles"))+" <kbd>H</kbd>";placeHint()}
{const b=document.createElement("button");b.id="hud-toggle";b.type="button";$("identity").appendChild(b);b.addEventListener("click",()=>toggleHud());let on=innerWidth<=700;try{const v=localStorage.getItem(HUD_KEY);if(v!==null)on=v==="1"}catch(e){}toggleHud(on)}
$("journal-btn").addEventListener("click",()=>requestScene(journal));$("trail-btn")?.addEventListener("click",()=>requestScene(moneyTrail));$("map-btn").addEventListener("click",()=>requestScene(mapDialog));$("menu-btn").addEventListener("click",()=>requestScene(menu));$("route-btn").addEventListener("click",setRoute);
$("touch-interact").addEventListener("click",()=>interact());
$("status-btn").addEventListener("click",()=>requestScene(dossier));$("portrait-btn").addEventListener("click",()=>requestScene(dossier));
$("creator-lang").addEventListener("click",chooseLang);
$("creator-cancel").addEventListener("click",()=>{clearTimeout(creatorTimer);$("creator").hidden=true;$("start").hidden=false;refresh()});
$("gender-options").addEventListener("click",ev=>{
 const b=ev.target.closest("[data-gender]");if(!b)return;
 clearTimeout(creatorTimer);
 creatorDraft.gender=b.dataset.gender;
 creatorDraft.message="";
 if(b.dataset.gender==="female"){
  creatorDraft.message=L("CLUB INTERFACE ERROR · selection overwritten.","ERROR DE INTERFAZ DEL CLUB · selección modificada.");
  renderCreator();
  creatorTimer=setTimeout(()=>{creatorDraft.gender="male";creatorDraft.message=L("The club's menu changed the selection to Male.","El menú del club cambió la selección a Hombre.");renderCreator();},380);
 }else renderCreator();
});
function unavailableRace(ev){
 const b=ev.target.closest("[data-race][aria-disabled='true']");if(!b)return;
 $("creator-message").textContent=L("Unavailable for selection in this fictional club.","No disponible para seleccionar en este club ficticio.");
}
$("race-options").addEventListener("pointerover",unavailableRace);
$("race-options").addEventListener("focusin",unavailableRace);
$("race-options").addEventListener("click",ev=>{
 const b=ev.target.closest("[data-race]");if(!b)return;
 if(b.dataset.race!=="white"){unavailableRace(ev);return}
 creatorDraft.race="white";creatorDraft.message=L("The club's only enabled option. That is the joke.","La única opción habilitada por el club. Esa es la broma.");renderCreator();
});
$("creator-play").addEventListener("click",()=>{if(creatorDraft.gender!=="male"||creatorDraft.race!=="white")return;const s=defaultState();s.locale=state.locale;begin(s)});

const keys={w:"up",arrowup:"up",a:"left",arrowleft:"left",s:"down",arrowdown:"down",d:"right",arrowright:"right"};
window.addEventListener("keydown",e=>{
 if(!started)return;
 const k=e.key.toLowerCase();
 if(k==="escape"){e.preventDefault();if(sceneLocked()){if(!modal||$("overlay").hidden)resumeRequiredScene();return;}if(["promotion","auditor-promotion","office-promotion","growth"].includes(modal?.kind))return;if(modal)closeModal();else menu();return}
 if(k==="r"&&!e.repeat){e.preventDefault();recoverPlayer();return;}
 if(modal||sceneLocked())return;
 if(keys[k]){e.preventDefault();pressed.add(keys[k]);return}
 if(e.repeat)return;
 if(k==="e"){e.preventDefault();interact()}else if(k==="j"){e.preventDefault();journal()}else if(k==="m"){e.preventDefault();mapDialog()}else if(k==="i"){e.preventDefault();dossier()}else if(k==="t"){e.preventDefault();moneyTrail()}else if(k==="h"){e.preventDefault();toggleHud()}
});
window.addEventListener("keyup",e=>{const k=keys[e.key.toLowerCase()];if(k)pressed.delete(k)});
window.addEventListener("blur",()=>{pressed.clear();save()});
for(const b of document.querySelectorAll("[data-dir]")){
 b.addEventListener("pointerdown",e=>{e.preventDefault();b.setPointerCapture(e.pointerId);pressed.add(b.dataset.dir)});
 for(const ev of ["pointerup","pointercancel","lostpointercapture"])b.addEventListener(ev,()=>pressed.delete(b.dataset.dir))
}
$("world").tabIndex=0;
$("world").addEventListener("pointerdown",e=>{
 if(!started||modal)return;
 e.preventDefault();const r=$("world").getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
 let best=null,bd=Infinity;
 for(const t of G.targets(state.area,state)){const p=world.project(t.x,t.y);let d=Math.min(Math.hypot(p.x-x,p.y-y),Math.hypot(p.x-x,p.y-35*world.zoom-y));if(d<bd&&d<40){best=t;bd=d}}
 if(best){if(Math.hypot(state.x-best.x,state.y-best.y)<1.55)interact(best);else go(best,best)}
 else go(world.unproject(x,y));
});
$("mini").addEventListener("pointerdown",e=>{
 if(!started||modal||state.area!=="town")return;
 e.preventDefault();const r=$("mini").getBoundingClientRect(),x=(e.clientX-r.left)/r.width*D.world.width,y=(e.clientY-r.top)/r.height*D.world.height;
 let best=null,dist=2.4;for(const o of G.targets("town",state).filter(t=>t.type==="door")){const d=Math.hypot(o.x-x,o.y-y);if(d<dist){dist=d;best=o}}
 if(best)go(best,best);else go({x,y})
});
window.addEventListener("resize",()=>world.resize());
window.addEventListener("beforeunload",save);
document.addEventListener("visibilitychange",()=>{if(document.hidden){pressed.clear();stopVoice();stopSiren();save()}});
function tick(now){
 const dt=Math.min(.05,Math.max(0,(now-last)/1000));last=now;
 requestAnimationFrame(tick);
 if(started){
  if((modal&&($("overlay").hidden||!$("panel").firstElementChild))||(!modal&&sceneLocked())){closeModal();resumeRequiredScene();}
  if(!modal&&!sceneLocked())stepReleaseWalk(dt);update(dt);
 }
 updateSiren();paintIncome(dt);world.render(state,dt,points,activeId(),state.locale);
}
// Read-only inspection surface for browser-based smoke tests; no mutation or teleport.
window.GOL_RPG={snapshot:()=>copy({state,started,modal,route:points,queued:queued?.id||null}),screen:(x,y)=>world.project(x,y),targets:()=>copy(G.targets(state.area,state)),version:"0.10.1"};
document.title="Game of Loans — The Harbor District (0.10.1)";document.querySelector(".version").textContent="WALKABLE RPG · 0.10.1 · OFFLINE";refresh();requestAnimationFrame(tick);
})();