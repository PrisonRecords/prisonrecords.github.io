(() => {
  const sections = new Set(['#accounts', '#maps', '#evidence', '#episodes']);
  function route() {
    const hash = window.location.hash;
    if (/^#(?:part-\d\d|player-\d\d|governor-film|governor-records)$/.test(hash)) {
      window.location.replace(document.body.dataset.seriesGuide + hash);
      return;
    }
    if (/^#(?:record=|set=|q=)/.test(hash) || ['#records', '#notes', '#sources', '#data'].includes(hash)) {
      window.location.replace('records-search.html' + hash);
      return;
    }
    for (const link of document.querySelectorAll('.language a')) {
      link.hash = sections.has(hash) ? hash : '';
    }
  }
  route();
  window.addEventListener('hashchange', route);
})();
