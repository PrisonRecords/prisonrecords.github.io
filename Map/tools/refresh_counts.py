#!/usr/bin/env python3
"""Refresh the public coverage page from the current CSV and notebook indexes."""
from pathlib import Path
import argparse,csv,importlib.util,json,re

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',required=True,type=Path);a=ap.parse_args();r=a.repo.resolve()
    def read(p):return (r/p).read_text(encoding='utf-8-sig')
    def rows(p):return list(csv.DictReader((r/p).open(encoding='utf-8-sig',newline='')))
    def put(p,t):
        f=r/p;b=t.encode('utf8')
        if not f.exists() or f.read_bytes()!=b:f.write_bytes(b)
    manifest=json.loads(read('Map/database/build-manifest.json'));c=dict(manifest['counts'])
    g=read('Map/records.js');graph=json.JSONDecoder().raw_decode(g[g.index('=')+1:].lstrip())[0]
    coverage=rows('Parishes/Parish review coverage.csv');dis=rows('Parishes/Sheriff disclosure register.csv')
    c.update(source_commit=manifest['git_commit'],source_tree=manifest['git_tree'],graph_source_citations=c['map_nodes_citations']+c['map_relationships_citations'],saved_views=len(graph['routes']),parish_review_rows=len(coverage),sheriff_disclosure_filings=len(dis),sheriff_disclosure_parishes=len({x['parish'] for x in dis}),public_notes=len(rows('Trilium/NOTE_INDEX.csv')))
    assert len(graph['cards'])==c['nodes'] and len(graph['edges'])==c['relationships']
    put('Map/publication-counts.json',json.dumps(c,indent=2)+'\n')
    text=read('Map/README.md')
    text=re.sub(r'\d[\d,]* records, \d[\d,]* relationships and \d[\d,]* saved views',f"{c['nodes']:,} records, {c['relationships']:,} relationships and {c['saved_views']:,} saved views",text)
    text=re.sub(r'\d[\d,]* evidence questions and findings',f"{c['evidence_questions']:,} evidence questions and findings",text)
    text=re.sub(r'Of the \d[\d,]* relationships, \d[\d,]* carry',f"Of the {c['relationships']:,} relationships, {c['relationships_with_citations']:,} carry",text)
    text=re.sub(r'identifies the \d+ in this review',f"identifies the {len(coverage)} in this review",text)
    put('Map/README.md',text)
    sp=importlib.util.spec_from_file_location('reader',r/'Map/tools/refresh_reader.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
    body='<section class="subpage"><p class="eyebrow">Current evidence coverage</p><h1>What is in this edition?</h1><p>Begin with a case, then use the map, receipts and notebook to inspect its records.</p><div class="table-wrap"><table><thead><tr><th>Collection</th><th>Current records</th><th>Open</th></tr></thead><tbody>'
    for title,key,path in [('Map items','nodes','Map/map.html'),('Typed relationships','relationships','Map/relationships.html'),('Saved map views','saved_views','Map/map.html'),('Financial entries','financial_entries','Map/records-search.html'),('Claim receipts','claims','Map/database/index.html'),('Evidence questions','evidence_questions','Map/records/mechanisms/register.csv'),('Graph citation occurrences','graph_source_citations','Map/citation-review.csv'),('Source-register rows including ledger','source_index_rows','Map/Source registers/map-source-links.csv'),('Public notebook notes','public_notes','Trilium/index.html')]:
        body+=f'<tr><td>{title}</td><td>{c[key]:,}</td><td><a href="{m.url(path)}">Open records</a></td></tr>'
    body+='</tbody></table></div><p><a href="'+m.url('Map/database/build-manifest.json')+'">Input hashes and database checks</a> · <a href="'+m.url('Map/publication-counts.json')+'">Count data</a></p><h2>Government registers</h2><p>The earlier coverage page retains the government rosters, jurisdiction tables and original scope notes.</p><p><a href="coverage-20261206.html">Open the dated government-register guide</a> · <a href="'+m.url('Map/comparative-studies/index.html')+'">Current comparative studies</a></p></section>'
    put('Map/government-data/index.html',m.document('Current evidence coverage',body,canonical=m.url('Map/government-data/index.html')))
    print(json.dumps(c))

if __name__=='__main__':main()
