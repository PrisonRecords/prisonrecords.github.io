'use strict';
// Keep historical deep links working while the home page becomes the viewing guide.
(() => {
 const h=location.hash;
 if(document.body.dataset.page==='home' && (/^#(?:record=|set=|q=)/.test(h)||['#records','#notes','#data','#sources'].includes(h))){
   location.replace('records-search.html'+h);return;
 }
 if(document.body.dataset.page==='films'){
   const legacy=['feature','money-fee','union-quarter','money-quick','money','ethics-quick','ethics','history-quick','history'];
   location.replace(legacy.includes(h.slice(1))?'films-archive.html'+h:'index.html'+(/^#part-\d\d$/.test(h)?h:'#episodes'));return;
 }
 function openPart(){const h=location.hash;if(!/^#part-\d\d$/.test(h))return;const article=document.getElementById(h.slice(1));if(article){const d=article.querySelector('details');if(d)d.open=true;}}
 openPart();addEventListener('hashchange',openPart);
 document.querySelectorAll('video').forEach(v=>v.addEventListener('play',()=>document.querySelectorAll('video').forEach(other=>{if(other!==v)other.pause()})));
 document.querySelectorAll('.player').forEach(d=>d.addEventListener('toggle',()=>{if(!d.open)d.querySelector('video')?.pause()}));
})();
