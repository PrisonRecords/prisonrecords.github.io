// Runs before either bundled chapter. Keep the browser game's file-based save format.
(() => {
  'use strict';
  const bridge = window.GameOfLoansFiles;
  if (!bridge) return;
  const blobs = new Map();
  const create = URL.createObjectURL.bind(URL);
  const revoke = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = function(blob) {
    const url = create(blob);
    if (blob instanceof Blob && blob.size <= 1048576) blobs.set(url, blob);
    return url;
  };
  URL.revokeObjectURL = function(url) { blobs.delete(url); return revoke(url); };
  function saveAnchor(anchor) {
    const file = blobs.get(anchor.href);
    if (!file || !anchor.hasAttribute('download')) return false;
    file.text().then(body => bridge.exportJson(anchor.download, body));
    // The web game starts downloading immediately. Android still needs the
    // player's destination; its native confirmation follows the actual write.
    setTimeout(() => {
      const message = document.getElementById('message');
      if (message) message.textContent = '';
    }, 0);
    return true;
  }
  const htmlClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function() {
    if (!saveAnchor(this)) return htmlClick.call(this);
  };
  document.addEventListener('click', e => {
    const anchor = e.target.closest?.('a');
    if (!anchor) return;
    if (saveAnchor(anchor)) {
      e.preventDefault();
    } else if (anchor.origin !== location.origin && anchor.protocol === 'https:' && e.isTrusted) {
      e.preventDefault();
      bridge.openSource(anchor.href);
    }
  }, true);
  function rememberLanguage() {
    const locale = document.documentElement.lang;
    if (locale === 'en' || locale === 'es') bridge.rememberLanguage(locale);
  }
  new MutationObserver(rememberLanguage).observe(document.documentElement, {
    attributes: true, attributeFilter: ['lang']
  });
  addEventListener('DOMContentLoaded', rememberLanguage, { once: true });
})();
