/* Optional hands-on comparisons. An exhibit explains a record without changing the player's save. */
(() => {
  'use strict';
  const exhibitData = {
    'governor-parole': {
      en: ['Check an eight-year sentence', 'Use the earlier offense date', 'Use the later offense date',
        'Two of eight years served. Under the earlier rule, this eligible adult could be considered for parole.',
        'Same sentence. With the later offense date, the ordinary hearing is unavailable. The example concerns eligibility for a hearing.'],
      es: ['Compara dos penas de ocho años', 'Delito anterior al corte', 'Delito posterior al corte',
        'Dos de ocho años cumplidos. Con la regla anterior se podía estudiar la libertad condicional de esta persona.',
        'La misma pena. Por la fecha posterior del delito, ya no tiene acceso a la audiencia ordinaria. El ejemplo trata del derecho a una audiencia.']
    },
    'governor-quotes': {
      en: ['Try the same $18,000 purchase', 'Old $10,000 cutoff', 'New $30,000 cutoff',
        'The purchase is above the old cutoff. The office needed competitive quotes under that rule.',
        'The purchase fits below the new cutoff. This covered purchase can proceed without competitive quotes.'],
      es: ['Prueba con la misma compra de $18.000', 'Límite anterior de $10.000', 'Límite nuevo de $30.000',
        'El precio supera el límite anterior. Esta regla exigía comparar cotizaciones.',
        'La misma compra queda por debajo del límite nuevo. Puede tramitarse sin pedir cotizaciones competidoras.']
    },
    'commerce-conflict': {
      en: ['Open the personnel file', 'Before resignation', 'After resignation',
        'At BGC, Lutnick held two roles: chair and CEO.', 'Both titles ended on February 18, 2025. The later waiver still restricted specific matters involving the named firms.'],
      es: ['Abre el expediente de cargos', 'Antes de renunciar', 'Después de renunciar',
        'Lutnick tenía dos cargos en BGC: presidente del consejo y director ejecutivo.', 'Ambos cargos terminaron el 18 de febrero de 2025. La dispensa posterior mantuvo restricciones para asuntos concretos de las empresas nombradas.']
    }
  };
  const styles=document.createElement('style');
  styles.textContent='.exhibit{padding:14px 16px;margin:14px 0;border:1px solid #655843;border-radius:8px;background:#19201e;color:#f3e9d3}.exhibit h3{font:600 17px Georgia,serif;margin:0 0 9px}.exhibit-controls{display:flex;gap:6px;flex-wrap:wrap}.exhibit-controls button{padding:7px 9px;border:1px solid #76664b;border-radius:3px;color:#f7efd9;background:#222b28;font:600 12px system-ui;cursor:pointer}.exhibit-controls button[aria-pressed=true]{color:#201c14;background:#e5c794}.exhibit .ex-note{font:14px/1.45 system-ui;margin:10px 0 0}.exhibit-years{display:grid;max-width:420px;grid-template-columns:repeat(8,1fr);gap:4px;margin:10px 0 0}.exhibit-years span{padding:4px;text-align:center;border:1px solid #665a47;color:#e5d9bb;font:13px system-ui}.exhibit-years .served{background:#bb9761;color:#0f1a18}.exhibit-years span.check{outline:2px solid #e9cc86;outline-offset:1px}.ex-stamps{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}.ex-stamps span{background:#eadfca;color:#202019;padding:4px 8px;font:600 13px Georgia,serif}.ex-stamps b{color:#90472b;display:inline-block;transform:rotate(-3deg);margin-left:5px;animation:officestamp .22s ease-out both}@keyframes officestamp{from{opacity:0;transform:scale(1.4) rotate(-8deg)}to{opacity:1;transform:scale(1) rotate(-3deg)}}@media(prefers-reduced-motion:reduce){.ex-stamps b{animation:none}}';
  document.head.append(styles);
  function el(tag,text){const n=document.createElement(tag);if(text)n.textContent=text;return n;}
  function mount() {
    const host=document.getElementById('case-exhibit');
    if(!host||host.firstChild)return;
    const id=document.body.dataset.action,lang=document.documentElement.lang==='es'?'es':'en',d=exhibitData[id]?.[lang];
    if(!d)return;
    const panel=el('section');panel.className='exhibit';panel.append(el('h3',d[0]));
    const controls=el('div');controls.className='exhibit-controls';panel.append(controls);
    const buttons=[el('button',d[1]),el('button',d[2])];
    controls.append(...buttons);
    const diagram=el('div'),note=el('p');note.setAttribute('aria-live','polite');note.className='ex-note';panel.append(diagram,note);
    function draw(side){
      buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===side)));note.textContent=d[3+side];diagram.replaceChildren();
      if(id==='governor-parole'){
        diagram.className='exhibit-years';diagram.setAttribute('aria-hidden','true');
        for(let year=1;year<=8;year++){const cell=el('span',String(year));if(year<=2)cell.classList.add('served');if(year===2&&!side)cell.classList.add('check');diagram.append(cell)}
      }
      if(id==='commerce-conflict'){
        diagram.className='ex-stamps';
        for(const role of (lang==='es'?['Consejo','Dirección']:['Chair','CEO'])){const tag=el('span',role);if(side)tag.append(el('b',lang==='es'?'RENUNCIÓ':'RESIGNED'));diagram.append(tag)}
      }
    }
    buttons.forEach((b,i)=>b.onclick=()=>draw(i));draw(0);host.append(panel);
  }
  new MutationObserver(mount).observe(document.body,{childList:true,subtree:true});mount();
})();
