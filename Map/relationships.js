'use strict';
const graph = window.RECORDS;
const cards = new Map(graph.cards.map(card => [card.id, card]));
const edges = new Map(graph.edges.map(edge => [edge.id, edge]));
const byId = id => document.getElementById(id);
const search = byId('q');
const coverage = byId('coverage');
const normal = value => String(value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const navLabels = new Set(['chapter reference', 'related investigation chapter']);
const group = edge => navLabels.has(edge.label.toLowerCase()) ? 'chapter' : edge.sources.length ? 'cited' : 'uncited';
const groups = {chapter: 'Chapter navigation', cited: 'Citation on relationship', uncited: 'No citation on relationship'};
const textIndex = new Map(graph.edges.map(edge => {
  const entities = [cards.get(edge.from), cards.get(edge.to)];
  const terms = entities.flatMap(card => [card.name,card.caption]);
  return [edge.id, normal([edge.id, edge.label, edge.notes, ...terms, ...edge.sources.map(s => s.title)].join(' '))];
}));
function add(parent, tag, content) {
  const element = document.createElement(tag);
  if (content !== undefined) element.textContent = content;
  parent.append(element);
  return element;
}
function link(parent, title, href) {
  const a = add(parent, 'a', title);
  a.href = href;
  return a;
}
function endpoint(parent, id) {
  const card = cards.get(id);
  link(parent, card.name, 'records-search.html#record=' + encodeURIComponent(id));
  add(parent, 'small', [card.kind, card.caption].filter(Boolean).join(' · '));
}
function detail(edge) {
  const panel = byId('detail');
  panel.replaceChildren();
  add(panel, 'small', edge.id + ' · ' + groups[group(edge)]);
  add(panel, 'h2', edge.label);
  const dl = add(panel, 'dl');
  add(dl, 'dt', 'From'); endpoint(add(dl,'dd'), edge.from);
  add(dl, 'dt', 'To'); endpoint(add(dl,'dd'), edge.to);
  if (edge.notes) add(panel, 'p', edge.notes);
  const sourceTitle = add(panel,'h3', 'Sources on this relationship (' + edge.sources.length + ')');
  if (edge.sources.length) {
    const list = add(panel, 'ol');
    for (const source of edge.sources) {
      const item = add(list, 'li');
      const target = window.mapSourceTarget(source);
      link(item, source.title || 'Open source', target);
      add(item, 'small', source.locator || 'Page or row locator not supplied.');
    }
  } else {
    add(panel, 'p', group(edge) === 'chapter'
      ? 'This link connects a record to a chapter. Use the two records above to inspect the underlying evidence.'
      : 'Check the records at both ends for supporting evidence. The map does not supply a citation for this relationship.');
  }
  const wrap = add(panel, 'p');
  link(wrap,'Show connections on map','map.html#' + new URLSearchParams({view:'local',center:edge.from,id:edge.from}));
  wrap.append(' · ');
  link(wrap,'Link to this item','#' + new URLSearchParams({edge:edge.id}));
}
let matches = [];
let displayed = 0;
function appendItems() {
  const list = byId('results');
  for (const edge of matches.slice(displayed, displayed + 30)) {
    const row = add(list,'li');
    link(row, cards.get(edge.from).name + ' → ' + cards.get(edge.to).name, '#' + new URLSearchParams({edge:edge.id,q:search.value,coverage:coverage.value}));
    add(row,'small',edge.label + ' · ' + groups[group(edge)]);
  }
  displayed = Math.min(matches.length,displayed + 30);
  byId('count').textContent = displayed.toLocaleString() + ' shown of ' + matches.length.toLocaleString() + ' relationships';
  byId('more').hidden = displayed >= matches.length;
}
function setFilters(updateAddress) {
  byId('results').replaceChildren();
  byId('detail').replaceChildren();
  const terms = normal(search.value.trim()).split(/\s+/).filter(Boolean);
  matches = graph.edges.filter(edge => (coverage.value === 'all' || group(edge) === coverage.value) && terms.every(term => textIndex.get(edge.id).includes(term)));
  displayed = 0;
  appendItems();
  if (updateAddress) history.replaceState(null,'','#' + new URLSearchParams({q:search.value,coverage:coverage.value}));
}
function readAddress() {
  const params = new URLSearchParams(location.hash.slice(1));
  search.value = params.get('q') || '';
  coverage.value = ['cited','uncited','chapter'].includes(params.get('coverage')) ? params.get('coverage') : 'all';
  setFilters(false);
  const id = params.get('edge');
  if (id) {
    if (edges.has(id)) detail(edges.get(id));
    else add(byId('detail'),'p','Unknown relationship ID. Search by name or select a listed item.');
    byId('detail').focus({preventScroll:true});
    if (matchMedia('(max-width:820px)').matches) byId('detail').scrollIntoView();
  } else if(matches.length) detail(matches[0]);
}
search.addEventListener('input', () => setFilters(true));
coverage.addEventListener('change', () => setFilters(true));
byId('more').addEventListener('click',appendItems);
window.addEventListener('hashchange',readAddress);
readAddress();
