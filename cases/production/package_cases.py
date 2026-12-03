"""Package the reviewed Case Files in the existing public repository."""
import argparse, hashlib, html, json, os, pathlib, re
from urllib.parse import unquote, urlsplit

REPO_URL='https://github.com/PrisonRecords/prisonrecords.github.io'
RAW='https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/'
TIKTOK='https://www.tiktok.com/@nomoreprisonforpr'
X='https://x.com/geethecat'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def put(p,data):
    data=data.encode('utf-8') if isinstance(data,str) else data
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists() and p.read_bytes()==data:return
    t=p.with_name(p.name+'.cases-tmp');t.write_bytes(data);os.replace(t,p)
def js(p,x):put(p,json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def cell(x):return str(x).replace('|','\\|').replace('\n',' ')
def fhash(f):return hashlib.sha256((json.dumps(f,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()).hexdigest()
def route(f):return f"{f['language']}/{f['part']:02}"
def stamp(t):return f'{int(t)//60:02}:{int(t)%60:02}'
def clean(x):
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k not in ['native_path','local_path','original_input','original_key','author','creatorUserMail','creatorUserId','production','output','encoded_frame']}
    if isinstance(x,list):return [clean(v) for v in x]
    return x

def front(repo,prod,m):
    receipt=prod/'front-receipt.json'
    if receipt.exists():
        previous=read(receipt)
        for path,expected in previous['postimages'].items():assert sha(repo/path)==expected,('Navigation changed',path)
        return
    pre=read(prod/'repo-preimages.json')
    for x in pre['files']:assert sha(repo/x['path'])==x['sha256'],x['path']
    for x in pre['files']:
        path=x['path'];old=x['content'];es='/es/' in path or path=='es/README.md'
        prefix='../../' if path.startswith('course/') and path.count('/')==2 else '../' if '/' in path else ''
        if path=='README.md':
            block='''## New: Case Files · Casos

**Five new cases, in English and Spanish.** Follow the promise and the signed orders, disclosed lobbying, a $500 million share buyback, a local welfare-fund transfer and Florida's repair funding.

[**Watch the new English cases**](cases/en/README.md) · [**Ver los nuevos casos en español**](cases/es/README.md) · [Evidence and connections](cases/README.md) · [New publication status](cases/PUBLICATION.md)

The 17-part course below supplies the foundation. Each new case links to its related lessons. [TikTok](https://www.tiktok.com/@nomoreprisonforpr) carries the videos; [@geethecat on X](https://x.com/geethecat) shares the releases and public records.

'''
            old=old.replace('## The course\n',block+'## The course\n',1)
        else:
            block=(f"\n## {'Nuevos casos' if es else 'New Case Files'}\n\n"
                + (f"[Cinco casos nuevos en español]({prefix}cases/es/README.md) · [English]({prefix}cases/en/README.md) · [Estado de publicación]({prefix}cases/PUBLICATION.md). Cada caso enlaza las partes correspondientes de este curso.\n" if es else f"[Five new cases in English]({prefix}cases/en/README.md) · [Español]({prefix}cases/es/README.md) · [Publication status]({prefix}cases/PUBLICATION.md). Each case links to the relevant core lessons.\n"))
            old=old.rstrip()+'\n'+block
        put(repo/path,old)
    js(receipt,{'base_commit':pre['base_commit'],'updated':[x['path'] for x in pre['files']],'postimages':{x['path']:sha(repo/x['path']) for x in pre['files']}})

def build(repo,prod,m):
    c=repo/'cases';c.mkdir(exist_ok=True)
    put(c/'.gitattributes','* -text\n*.mp4 binary\n*.jpg binary\n*.png binary\n*.pdf binary\n')
    put(c/'script.json',(prod/'script.json').read_bytes())
    pub=read(prod/'publication-status.json') if (prod/'publication-status.json').exists() else {'as_of':m['as_of'],'posts':[]}
    posts={x['key']:x for x in pub['posts']}
    xpub=read(prod/'x-publication.json') if (prod/'x-publication.json').exists() else {'posts':[]}
    xposts={p['key']:p for p in xpub['posts'] if p.get('key')}
    js(c/'publication.json',clean(pub));js(c/'x-publication.json',clean(xpub))
    sources=['# Case Files: original sources','','[New case index](README.md) · [Main course sources](../course/SOURCES.md)','','These sources support the new dated cases. Source notes distinguish a policy decision, a spending authorization, a reported expense and an actual recorded payment.','','| ID | Record | Date and location | Finding and limits |','| --- | --- | --- | --- |']
    for k,s in m['sources'].items():sources.append(f"| {k} | [{cell(s['title'])}]({s['url']}) | {cell(s.get('date',''))} · {cell(s.get('pages',s.get('page','')))} | {cell(s.get('claim',''))} {cell(s.get('limitations',''))} |")
    put(c/'SOURCES.md','\n'.join(sources)+'\n')
    state=prod/'state-evidence';allow=read(state/'publication-allowlist.json')
    evidence=['# Additional state evidence','','[English notes](state-companion-en.md) · [Notas en español](state-companion-es.md) · [All case sources](../SOURCES.md)','','Primary PDFs are unchanged copies checked against their reviewed hashes. The voucher JSON is a clearly identified editorial extraction. Its GEO entry is separate from the repair appropriation.','','| File | Original source | SHA-256 |','| --- | --- | --- |']
    for item in allow['files']:
        src=state/item['path'];assert src.stat().st_size==item['bytes'] and sha(src)==item['sha256'],item['path']
        name=pathlib.Path(item['path']).name;put(c/'evidence'/name,src.read_bytes())
        link=f"[Original]({item['source_url']})" if item.get('source_url') else 'Editorial source notes / extraction'
        evidence.append(f"| [{name}]({name}) | {link} | `{item['sha256']}` |")
    put(c/'evidence'/'README.md','\n'.join(evidence)+'\n')
    records=[]
    for f in m['films']:
        src=prod/'outputs'/f['key'];r=read(src/'render_receipt.json')
        assert r['film_sha256']==fhash(f) and r['manifest_sha256']==sha(prod/'script.json'),f['key']
        assert r['full_decode_pass'] and r['width']==1080 and r['height']==1920 and sha(src/'short.mp4')==r['video_sha256']
        p=c/route(f)
        for a,b in [('short.mp4','video.mp4'),('Cover.jpg','cover.jpg'),('captions.srt','captions.srt'),('captions.vtt','captions.vtt'),('Narration.txt','narration.txt'),('timed.json','timing.json'),('encoded-check.jpg','contact.jpg')]:put(p/b,(src/a).read_bytes())
        js(p/'scenes.json',f);js(p/'verification.json',r)
        es=f['language']=='es';n=f['part'];total=f['total'];title=f"{'Caso' if es else 'Case'} {n}/{total} · {f['title']}"
        lines=['# '+title,'',f"**{f['module']}** · {'Español' if es else 'English'} · {stamp(round(r['seconds']))}",'',f"[{'Índice' if es else 'Case index'}](../README.md) · [{'English' if es else 'Español'}](../../{'en' if es else 'es'}/{n:02}/README.md)",'']
        nav=[]
        if n>1:nav.append(f"[{'Anterior' if es else 'Previous'}](../{n-1:02}/README.md)")
        if n<total:nav.append(f"[{'Siguiente' if es else 'Next'}](../{n+1:02}/README.md)")
        lines+=[' · '.join(nav),'']
        url=RAW+f'cases/{route(f)}/video.mp4'
        lines += [f'<a href="{url}"><img src="cover.jpg" width="260" alt="{html.escape(title,quote=True)}"></a>','',f"[{'Ver / descargar MP4' if es else 'Watch / download MP4'}]({url}) · [SRT](captions.srt) · [WebVTT](captions.vtt)",'']
        status=posts.get(f['key'],{})
        if status.get('publicUrl'):lines += [f"[{'Ver en TikTok' if es else 'Watch on TikTok'}]({status['publicUrl']})",'']
        elif status.get('scheduled'):lines += [f"{'Programado en TikTok' if es else 'Scheduled on TikTok'}: **{status['scheduled']}** ({status.get('timezone','America/Denver')}).",'']
        xstatus=xposts.get(f['key'],{})
        if xstatus.get('externalLink'):lines += [f"[{'Ver en X' if es else 'Watch on X'}]({xstatus['externalLink']})",'']
        elif xstatus.get('status')=='scheduled' and xstatus.get('dueAt'):
            lines += [f"{'Programado en X' if es else 'Scheduled on X'}: **{xstatus['dueAt'].replace('T',' ').replace('Z',' UTC')}**.",'']
        lines+=['## '+('Cómo encaja' if es else 'How this connects'),'']
        links=[f"[{'Parte' if es else 'Part'} {part}](../../../course/{f['language']}/{part:02}/README.md)" for part in f.get('prerequisites',[])]
        lines += [' · '.join(links),'',f.get('finding_es',f.get('finding','')) if es else f.get('finding',''),'']
        lines+=['## '+('Transcripción' if es else 'Transcript'),'']
        timing=read(src/'timed.json');timing=timing if isinstance(timing,list) else timing['scenes'];times={str(x['id']):x for x in timing}
        for s in f['scenes']:
            t=times.get(str(s['id']),{});lines += [f"### {stamp(t.get('start',0))} · {s['head']}",'',s['speak'],'']
        lines+=['## '+('Lo que demuestra el documento' if es else 'What the record establishes'),'',(f.get('claim_limits_es',f.get('claim_limits','')) if es else f.get('claim_limits','')),'']
        lines+=['## '+('Fuentes originales' if es else 'Original sources'),'']
        if n in [4,5]:lines += [f"[{'Notas y documentos adicionales' if es else 'Additional source notes and documents'}](../../evidence/state-companion-{f['language']}.md)",'']
        used=list(dict.fromkeys(k for s in f['scenes'] for k in s['source_id']))
        for k in used:
            s=m['sources'][k];lines.append(f"- [{s['title']}]({s['url']}) — {s.get('pages',s.get('page',''))} · {s.get('date','')}")
        lines+=['',('Traducción editorial. Narración sintética. Ilustraciones explicativas originales. Los subtítulos se estiman por frases dentro del audio medido. Cantidades en dólares estadounidenses.' if es else 'Synthetic narration and original explanatory illustrations. Caption timing is estimated by phrase inside measured narration. All amounts are U.S. dollars.'),'',f"[{'Fuentes y límites' if es else 'Sources and scope'}](../../SOURCES.md) · [GitHub](../../../README.md) · [TikTok]({TIKTOK}) · [X]({X})",'']
        put(p/'README.md','\n'.join(lines));records.append({'key':f['key'],'seconds':r['seconds'],'sha256':r['video_sha256'],'url':url})
    for lang in ['en','es']:
        es=lang=='es';films=sorted([f for f in m['films'] if f['language']==lang],key=lambda x:x['part'])
        lines=[f"# {'Casos: dinero y prisión' if es else 'Case Files: prison money'}",'',('**Cinco casos nuevos. Una pregunta y una ruta documental por video.**' if es else '**Five new cases. One question and one documented path per video.**'),'',f"[{'Curso principal: 17 partes' if es else 'Main course: 17 parts'}](../../course/{lang}/README.md) · [{'English' if es else 'Español'}](../{'en' if es else 'es'}/README.md) · [TikTok]({TIKTOK}) · [X]({X})",'','| '+('Caso | Tema | Video | Curso principal' if es else 'Case | Topic | Video | Core course')+' |','| --- | --- | --- | --- |']
        for f in films:
            n=f['part'];p=posts.get(f['key'],{});video=f"[MP4]({RAW}cases/{lang}/{n:02}/video.mp4)"
            if p.get('publicUrl'):video+=f" · [TikTok]({p['publicUrl']})"
            xp=xposts.get(f['key'],{})
            if xp.get('externalLink'):video+=f" · [X]({xp['externalLink']})"
            related=' · '.join(f"[{z}](../../course/{lang}/{z:02}/README.md)" for z in f.get('prerequisites',[]))
            lines.append(f"| {n}/{f['total']} | [{cell(f['title'])}]({n:02}/README.md) | {video} | {related} |")
        lines+=['',f"[{'Fuentes' if es else 'Sources'}](../SOURCES.md) · [{'Publicación' if es else 'Publication'}](../PUBLICATION.md) · [GitHub](../../README.md)",'']
        put(c/lang/'README.md','\n'.join(lines))
    put(c/'README.md','''# Case Files · Casos

**Five new cases in English and Spanish, connected to the 17-part Prison Money course.**

[**Watch in English**](en/README.md) · [**Ver en español**](es/README.md) · [Start the main course](../course/README.md)

| Case | Question | Records |
| --- | --- | --- |
| 1 | What happened to “drain the swamp”? | The promise, the ethics pledges and the signed repeals, including the separate DOJ contract policy. |
| 2 | What does CoreCivic lobby about? | Its own quarterly disclosure: expenses, named lobbyist, chambers and issues. |
| 3 | Where did the property-sale money go? | A company-reported $500 million payment for an accelerated share buyback. |
| 4 | What can a local welfare fund pay for? | Union Parish's accounting formula and an authorized transfer. |
| 5 | How does Florida fund private-prison repairs? | Statutory fund rules and a specific budget appropriation. |

These cases follow distinct records and jurisdictions. A filing reports an expense; a vote authorizes action; a payment record records a transaction. Each episode identifies which kind of evidence it uses. An executive action, donation or stock disclosure alone does not establish a purchased decision or personal profit.

[Original sources](SOURCES.md) · [Additional state evidence](evidence/README.md) · [Publication status](PUBLICATION.md) · [File checksums](release.json) · [TikTok](https://www.tiktok.com/@nomoreprisonforpr) · [@geethecat on X](https://x.com/geethecat)

Evidence checked December 3, 2026. Original schematic illustrations, synthetic narration and phrase-timed captions. English and editorial Spanish translation. All amounts are U.S. dollars.
''')
    publine=['# Case Files publication','','[Case index](README.md) · [Main course schedule](../course/PUBLICATION.md)','','GitHub holds all ten verified videos, transcripts, captions and original-source links. TikTok and X delivery are tracked separately below. Future scheduled posts have not yet been published.','','## TikTok','','| Case | Language | Status | Time / link |','| --- | --- | --- | --- |']
    for f in m['films']:
        p=posts.get(f['key'],{});when=f"[Live video]({p['publicUrl']})" if p.get('publicUrl') else p.get('scheduled','Awaiting social release')
        publine.append(f"| {f['part']}/{f['total']} | {f['language']} | {p.get('status','GITHUB_PUBLISHED')} | {when} |")
    publine+=['','TikTok scheduled times use America/Denver. X timestamps ending in Z are UTC.','','## X · @geethecat','','| Post | Status | Time / link |','| --- | --- | --- |']
    for p in xpub['posts']:publine.append(f"| {cell(p.get('label',p.get('key','Course introduction')))} | {p['status']} | "+(f"[Post]({p['externalLink']})" if p.get('externalLink') else p.get('dueAt',''))+' |')
    publine+=['','Promotion uses relevant topic hashtags and public links. No advertising, paid boost or purchased engagement. Publication is verified by platform status; future reach is unknown.','']
    put(c/'PUBLICATION.md','\n'.join(publine))
    for name in ['render_course.py','collect_course_receipts.py','run_course_wave.py','export_review_frames.py']:
        src=prod/'pipeline'/name
        if src.exists():put(c/'production'/name,src.read_bytes())
    put(c/'production'/'package_cases.py',pathlib.Path(__file__).read_bytes())
    put(c/'production'/'README.md','# Production notes\n\nThis expansion uses the existing offline cartoon, Kokoro narration, Qt animation and FFmpeg encoding pipeline. The manifest is pinned before production. Every video is decoded and checked for dimensions, sound, captions, hashes and visible layout. Graphics are explanatory illustrations, not genuine footage of private transactions. No model, font or third-party executable is bundled. To rerender, use a separate production folder containing script.json and a pipeline subfolder with these scripts, and pass the installed voice, graphics and Qt Python paths explicitly. The rendered files are written under outputs.\n')
    js(c/'media.json',records)
    for name in ['independent-visual-qa.json','pipeline-production-receipt.json','content-review.json']:
        src=prod/name
        if src.exists():js(c/'production'/name,clean(read(src)))

def checks(repo,prod,m):
    c=repo/'cases';files=[];links=[]
    for p in sorted(c.rglob('*')):
        if not p.is_file() or p.name=='release.json':continue
        files.append({'path':p.relative_to(c).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
        if p.suffix=='.md':
            for href in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
                url=urlsplit(href)
                if url.scheme or href.startswith('#'):continue
                target=(p.parent/unquote(url.path)).resolve()
                if not target.exists() and target!=(c/'release.json').resolve():links.append([str(p.relative_to(repo)),href])
    assert not links,links
    assert len(list(c.glob('??/??/video.mp4')))==len(m['films'])
    js(c/'release.json',{'schema':'prison-records-cases-release/1','as_of':m['as_of'],'approved_script_sha256':sha(prod/'script.json'),'films':len(m['films']),'cases_per_language':m['total_per_language'],'files':files})
    core=repo/'course'/'release.json';old=read(core)
    changes=[]
    for x in old['files']:
        p=repo/'course'/x['path'];actual=sha(p)
        if actual!=x['sha256']:
            assert x['path'] in ['README.md','en/README.md','es/README.md'],x['path']
            changes.append(x['path']);x.update(bytes=p.stat().st_size,sha256=actual)
    js(core,old)
    js(prod/'package-receipt.json',{'schema':'case-package/1','manifest_sha256':sha(prod/'script.json'),'films':len(m['films']),'case_files':len(files),'local_links':'PASS','core_navigation_updated':changes})
    print(json.dumps({'films':len(m['films']),'case_files':len(files),'local_links':'PASS','core_navigation_updated':changes}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=pathlib.Path,required=True);p.add_argument('--production',type=pathlib.Path,required=True);p.add_argument('--manifest-sha256',required=True);a=p.parse_args()
    assert sha(a.production/'script.json')==a.manifest_sha256
    m=read(a.production/'script.json');assert m['frozen'] and m['release_id']=='course-cases-20261203'
    front(a.repo,a.production,m);build(a.repo,a.production,m);checks(a.repo,a.production,m)
