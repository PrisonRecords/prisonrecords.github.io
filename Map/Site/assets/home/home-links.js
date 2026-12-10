(() => {
  const sections=new Set(['#federal','#louisiana','#accounts','#oversight','#parish-files','#studies','#maps','#evidence','#episodes']);
  function route(){
    const h=location.hash;
    if(/^#(?:part-\d\d|player-\d\d|governor-film|governor-records)$/.test(h)){location.replace(document.body.dataset.seriesGuide||'/Videos/watch.html');return;}
    if(/^#(?:record=|set=|q=)/.test(h)||['#records','#notes','#sources','#data'].includes(h)){location.replace((document.body.dataset.recordsSearch||'/Map/records-search.html')+h);return;}
    document.querySelectorAll('.language a').forEach(a=>a.hash=sections.has(h)?h:'');
    const aliases={'#evidence-summary':'#federal','#story-step-1':'#federal','#story-step-2':'#louisiana','#story-step-3':'#parish-files','#story-step-4':'#accounts','#story-step-5':'#oversight','#story-step-6':'#evidence','#maps':'#evidence'};
    if(aliases[h]){history.replaceState(null,'',aliases[h]);document.querySelector(aliases[h])?.scrollIntoView();}
  } route();addEventListener('hashchange',route);
})();
