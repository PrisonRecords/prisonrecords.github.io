"""Package the approved bilingual course into the existing GitHub archive."""
import argparse, copy, hashlib, html, json, os, pathlib, re, shutil
from urllib.parse import urlsplit, unquote

SHA='8e657eff0801706158d21802d03824a3fa89263e236a0e2d83262d4f6a0de0eb'
REPO_URL='https://github.com/PrisonRecords/prisonrecords.github.io'
RAW='https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/'
TIKTOK='https://www.tiktok.com/@nomoreprisonforpr'
ORIGINAL=TIKTOK+'/video/7714850219514449153'

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def put(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    data=s.encode('utf-8') if isinstance(s,str) else s
    if p.exists() and p.read_bytes()==data:return
    tmp=p.with_name(p.name+'.course-tmp');tmp.write_bytes(data);os.replace(tmp,p)
def js(p,d):put(p,json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def cell(s):return str(s).replace('|','\\|').replace('\n',' ')
def stamp(x):return f'{int(x)//60:02}:{int(x)%60:02}'
def film_hash(f):return hashlib.sha256((json.dumps(f,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8')).hexdigest()
def route(f):return f"{f['language']}/{f['part']:02}"
def clean(obj):
    if isinstance(obj,dict):return {k:clean(v) for k,v in obj.items() if k not in ['original_input','original_key','local_path','native_path','creatorUserMail','creatorUserId']}
    if isinstance(obj,list):return [clean(x) for x in obj]
    return obj

def prepare(repo,prod,m):
    marker=prod/'repo-prepare-receipt.json'
    pre=read(prod/'repo-preimages.json')
    if not marker.exists():
        for f in pre['files']:
            assert digest(repo/f['path'])==f['sha256'], f"Preimage changed: {f['path']}"
        for src,dest,notice in [
          ('films/README.md','films/archive.md','# Earlier film editions\n\n[Start the current 17-part English course](../course/en/README.md) · [Curso en español](../course/es/README.md).\n\nThese are historical editions. Earlier TikTok links may now be private; transcripts, evidence and downloadable files remain available. The original four-view film remains public at the user’s request.\n\n---\n\n'),
          ('es/README.md','es/archive.md','# Ediciones anteriores\n\n[Empieza el curso actual de 17 partes](../course/es/README.md).\n\nEstos son materiales anteriores. Algunos enlaces de TikTok pueden ser privados; se conservan transcripciones, fuentes y archivos descargables.\n\n---\n\n')]:
            target=repo/dest
            assert not target.exists(),f'Archive already exists: {dest}'
            put(target,notice+next(x['content'] for x in pre['files'] if x['path']==src))
        root_old=next(x['content'] for x in pre['files'] if x['path']=='README.md')
        retained='## Browse the public record'+root_old.split('## Browse the public record',1)[1]
        intro='''# PrisonRecords · Prison Money

**Follow the decisions. Follow the money. Check the records.**

Two complete, numbered courses explain how private custody developed, who makes the decisions, where money moves, and what public records establish. Each language has 17 short lessons with original animated diagrams, narration, captions and source notes.

[**Start in English — Part 1 of 17**](course/en/01/README.md) · [**Empieza en español — Parte 1 de 17**](course/es/01/README.md)

[English course](course/en/README.md) · [Curso en español](course/es/README.md) · [TikTok channel](https://www.tiktok.com/@nomoreprisonforpr) · [Publication status](course/PUBLICATION.md)

## The course

| Parts | What you will understand |
| --- | --- |
| 1–2 | How custody became a business; who decides charges, sentences and placement. |
| 3–7 | Trump’s detention policy, congressional votes, CoreCivic’s inaugural donation, paid empty capacity, federal property purchases and Trump’s disclosed investment. |
| 8–11 | Tennessee’s contract, contributions to governors’ campaigns, Louisiana’s release rules and the named vote on an abuse-survivor exception. |
| 12–14 | Payments between related companies, two legal owners, work-release pay deductions and prison-shop spending. |
| 15–17 | Documented abuse findings, corporate separation and changes to the ethics watchdog. |

The course uses dates and records to distinguish company receipts, public costs, accounting gains, campaign contributions and personal investments. CoreCivic and LaSalle are separate company networks. A connection is identified for what its source actually proves.

## Open the evidence

[Course source directory](course/SOURCES.md) · [Federal records and votes](course/evidence/federal-sources-en.md) · [State claims and all 39 Louisiana votes](course/evidence/state-sources-en.md) · [Guía de fuentes en español](course/evidence/state-sources-es.md)

Every lesson has a timecoded transcript and links to original documents. The public archive includes selected document excerpts, source locations, complete vote tables, bilingual claim notes and SHA-256 file checksums.

## Earlier editions

[**Original extended film — preserved publicly**](https://www.tiktok.com/@nomoreprisonforpr/video/7714850219514449153) · [Its transcript and sources](films/feature.md)

[Earlier English and bilingual films](films/archive.md) · [Ediciones anteriores en español](es/archive.md). Older materials remain available as an archive; the numbered course is the current starting point.

'''
        put(repo/'README.md',intro+retained)
        put(repo/'films/README.md','''# Videos and evidence

**Start with the current course: 17 short lessons in each language.**

[English — Part 1](../course/en/01/README.md) · [Español — Parte 1](../course/es/01/README.md) · [Full course index](../course/README.md) · [TikTok](https://www.tiktok.com/@nomoreprisonforpr)

The current course connects the history, federal policy, state contracts, company payments and oversight records in five sections. Each lesson includes its own transcript, original-source links, captions and downloadable video.

[Original extended film, kept public](https://www.tiktok.com/@nomoreprisonforpr/video/7714850219514449153) · [Original sources](feature.md) · [Earlier film archive](archive.md)

[Browse evidence by state](../records/README.md) · [Repository home](../README.md)
''')
        put(repo/'es/README.md','''# Dinero y prisión · Curso en español

**17 lecciones breves, en orden, con narración, gráficos y subtítulos en español.**

[**Empieza por la parte 1 de 17**](../course/es/01/README.md) · [Índice completo](../course/es/README.md) · [TikTok](https://www.tiktok.com/@nomoreprisonforpr)

El curso explica el origen del negocio, las decisiones federales, los contratos estatales, los pagos entre empresas, el dinero de los trabajadores y los controles públicos. Cada parte tiene transcripción, fuentes originales y video descargable.

[Fuentes y votaciones estatales](../course/evidence/state-sources-es.md) · [Fuentes federales](../course/evidence/federal-sources-es.md) · [Estado de publicación](../course/PUBLICATION.md) · [English course](../course/en/README.md)

Los documentos originales conservan su idioma. La traducción es editorial, no oficial. Las cantidades son dólares estadounidenses. La narración es sintética. Los subtítulos siguen frases de la narración; no son una alineación exacta de cada palabra.

[Ediciones anteriores](archive.md) · [Archivo principal](../README.md)
''')
        js(marker,{'schema':'course-repo-prepare/1','preimages':{f['path']:f['sha256'] for f in pre['files']},'changed':['README.md','films/README.md','es/README.md','films/archive.md','es/archive.md']})
    c=repo/'course';c.mkdir(exist_ok=True)
    put(c/'.gitattributes','* -text\n*.mp4 binary\n*.pdf binary\n*.png binary\n*.jpg binary\n')
    put(c/'script.json',(prod/'script.json').read_bytes())
    # The immutable approved script stays byte-identical; companion paths are all public.
    for f in m['films']:
        p=c/route(f);p.mkdir(parents=True,exist_ok=True)
        js(p/'scenes.json',clean(f))
    state=prod/'state-companion'
    for name in ['state-sources-en.md','state-sources-es.md','state-claim-matrix.json','state-claim-matrix.md','work-release-audit-2016.pdf']:
        src=state/name
        if src.exists():put(c/'evidence'/name,src.read_bytes())
    caption_file=prod/'publication-captions.json'
    if caption_file.exists():
        captions=read(caption_file);captions['final_manifest_sha256']=SHA
        captions['status']='Release metadata; see publication.json for delivery status.'
        js(c/'publication-captions.json',captions)
    archive_file=prod/'archive-status.json'
    if archive_file.exists():
        archive=read(archive_file);js(c/'archive.json',archive)
        lines=['# Earlier TikTok editions','','[Current course](README.md) · [Earlier downloadable films and sources](../films/archive.md)','','The original extended film remains public and pinned. Nineteen superseded TikTok editions were set to Only me; none were deleted. The saved visibility was checked again after reloading TikTok Studio. Earlier source pages and downloadable films remain in this repository.','','| Video | Saved visibility |','| --- | --- |']
        for x in archive['preserved']+archive['archived']:
            lines.append(f"| [{x['id']}]({TIKTOK}/video/{x['id']}) | {x['privacy']} |")
        lines += ['', 'Eight previously scheduled Spanish editions were retained as drafts so they would not interrupt the new course.','']
        put(c/'ARCHIVE.md','\n'.join(lines))
        old_catalog=repo/'films/archive.md'
        if old_catalog.exists():
            old=old_catalog.read_text('utf-8');put(old_catalog,old.replace('The original four-view film remains public at the user’s request.','The original extended film remains public.'))
    allowlist=prod/'federal-companion/publication-allowlist.json'
    if allowlist.exists():
        allowed=read(allowlist)
        for item in allowed['files']:
            assert item['source_directory'] in ['federal-companion','evidence']
            assert pathlib.Path(item['file']).name==item['file']
            assert item['public_target']=='course/evidence/'+item['file']
            src=prod/item['source_directory']/item['file']
            assert digest(src)==item['sha256'],item['file']
            put(repo/item['public_target'],src.read_bytes())
        js(c/'evidence/excerpt-verification.json',allowed['verification'])
    for src,name in [(prod/'pipeline/render_course.py','render_course.py'),(prod/'package_course.py','package_course.py')]:
        if src.exists():put(c/'production'/name,src.read_bytes())
    put(c/'production/README.md','''# Production notes

The approved bilingual script is in `../script.json`. Videos use original schematic artwork, synthetic narration and phrase captions. No paid media or music was purchased for this release.

The renderer runs separate validation, voice, graphics, preview, render and verification phases. It accepts explicit project, production and manifest paths and a pinned manifest SHA-256. Production used existing Kokoro, Pillow, Qt and FFmpeg installations; Windows Segoe fonts were available locally. Fonts, models and third-party binaries are not bundled here.

Each lesson's verification record includes its film-content hash, video hash, dimensions, duration, audio checks and full-decode result. Contact sheets are extracted from the encoded video. An unused contact-sheet tile is not a video frame. Captions are estimated by phrase inside measured scene narration; they are not word-level forced alignment.

The packager preserves earlier catalogs, copies verified media and evidence, builds bilingual navigation, and checks local links and release checksums. Run it against a separate working copy with explicit paths; its preparation phase intentionally updates the archive's course indexes.
''')
    put(c/'GLOSSARY.md','''# Plain-language glossary · Palabras claras

[English course](en/README.md) · [Curso en español](es/README.md)

| Term | Plain English | Español claro |
| --- | --- | --- |
| Contract | A written agreement about a job, service or sale and its terms. | Un acuerdo escrito sobre un trabajo, servicio o venta y sus condiciones. |
| Appropriation | A law making government money available for a stated purpose. Available money is not necessarily money already spent. | Una ley que pone dinero público a disposición de un fin. Dinero disponible no significa dinero ya gastado. |
| PAC | A political committee that raises or spends campaign money. Its funds are not the politician’s personal bank account. | Un comité político que recauda o gasta dinero de campaña. No es la cuenta personal del político. |
| LLC | A legal form of business. Shared owners do not automatically make separate companies responsible for one another’s debts. | Una forma legal de empresa. Compartir dueños no vuelve automáticamente a una empresa responsable de las deudas de otra. |
| LP | A limited partnership: another legal form for a business with partners. | Una sociedad con socios generales y socios de responsabilidad limitada. |
| Per diem | A payment or cost measured per day. | Un pago o costo calculado por día. |
| Parole | Release under supervision before a sentence ends, when the law allows it. Eligibility does not guarantee release. | Salida bajo supervisión antes de terminar la pena, cuando la ley lo permite. Cumplir los requisitos no garantiza salir. |
| Good-time credits | Credits that can reduce time served under the applicable rules. The rules and exceptions matter. | Descuentos que pueden reducir el tiempo de encierro según las reglas aplicables. Importan las condiciones y excepciones. |
| Gross pay | Wages before taxes and other deductions. | El sueldo antes de impuestos y otros descuentos. |
| Revenue | Money a business receives before subtracting its expenses. | El dinero que recibe una empresa antes de restar sus gastos. |
| Accounting gain on a sale | The sale amount, after relevant selling costs, minus the asset’s value in the books. It differs from the full cash payment. | El importe de venta, después de los gastos correspondientes, menos el valor del bien en los libros. No es todo el dinero cobrado. |
| Audit | A structured examination of records, operations or spending. Read what the auditors actually checked. | Una revisión organizada de documentos, operaciones o gastos. Hay que ver qué comprobaron los auditores. |
| Jury finding | A decision about facts in a particular case. It does not automatically apply to every related company or event. | Una conclusión sobre hechos de un caso concreto. No se aplica automáticamente a toda empresa o hecho relacionado. |

These are reading aids. The cited law, contract, audit or court record supplies the exact definition and scope for each lesson. Son ayudas de lectura; cada ley, contrato, auditoría o expediente citado fija el significado y alcance exactos.
''')
    print('Prepared course structure and preserved earlier catalogs.')

def media(repo,prod,m):
    done=[];missing=[]
    for f in m['films']:
        src=prod/'outputs'/f['key'];receipt=src/'render_receipt.json'
        if not receipt.exists():missing.append(f['key']);continue
        r=read(receipt)
        if r.get('film_sha256')!=film_hash(f):missing.append(f['key']+' (awaiting current revision)');continue
        assert r['full_decode_pass'] and r['width']==1080 and r['height']==1920
        assert digest(src/'short.mp4')==r['video_sha256']
        dest=repo/'course'/route(f)
        for a,b in [('short.mp4','video.mp4'),('Cover.jpg','cover.jpg'),('captions.srt','captions.srt'),('captions.vtt','captions.vtt'),('Narration.txt','narration.txt'),('timed.json','timing.json'),('encoded-check.jpg','contact.jpg')]:
            if (src/a).exists():put(dest/b,(src/a).read_bytes())
        js(dest/'verification.json',clean(r));done.append(f['key'])
    print(json.dumps({'copied':done,'missing':missing}))

def indexes(repo,prod,m):
    c=repo/'course';state=read(c/'evidence/state-claim-matrix.json')
    lessons={x['part']:x for x in state['lessons']}
    pub=read(prod/'publication-status.json') if (prod/'publication-status.json').exists() else {'posts':[]}
    posts={x['key']:x for x in pub.get('posts',[])}
    source_lines=['# Original sources and precise locations','','[Course index](README.md) · [Federal evidence](evidence/federal-sources-en.md) · [State evidence](evidence/state-sources-en.md)','','The source list is tied to the approved course script, dated December 3, 2026. Each lesson also links directly to its own sources.','','| ID | Original document | Location / date | What it establishes and limits |','| --- | --- | --- | --- |']
    for ident,s in m['sources'].items():
        note=s.get('claim','')+' '+s.get('limitations','')
        source_lines.append(f"| {ident} | [{cell(s['title'])}]({s['url']}) | {cell(s.get('pages',s.get('page','')))} · {cell(s.get('date',''))} | {cell(note.strip())} |")
    put(c/'SOURCES.md','\n'.join(source_lines)+'\n')
    for f in m['films']:
        lang=f['language'];es=lang=='es';n=f['part'];p=c/route(f)
        status=posts.get(f['key'],{})
        timed=read(p/'timing.json') if (p/'timing.json').exists() else None
        rows=timed if isinstance(timed,list) else timed.get('scenes',[]) if timed else []
        times={str(s['id']):s for s in rows}
        receipt=read(p/'verification.json') if (p/'verification.json').exists() else {}
        title=f"{'Parte' if es else 'Part'} {n}/17 · {f['title']}"
        runtime=stamp(round(receipt['seconds'])) if receipt else '—'
        lines=[f'# {title}','',f"**{f['module']}** · {'Español' if es else 'English'} · {runtime}",'',f"[{'Índice' if es else 'Course index'}](../README.md) · [{'English' if es else 'Español'}](../../{'en' if es else 'es'}/{n:02}/README.md)", '']
        nav=[]
        if n>1:nav.append(f"[{'Anterior' if es else 'Previous'}: {n-1}](../{n-1:02}/README.md)")
        if n<17:nav.append(f"[{'Siguiente' if es else 'Next'}: {n+1}](../{n+1:02}/README.md)")
        lines+=[' · '.join(nav),'']
        raw=RAW+f'course/{route(f)}/video.mp4'
        if (p/'video.mp4').exists():
            lines += [f'<a href="{raw}"><img src="cover.jpg" width="260" alt="{html.escape(title,quote=True)}"></a>','',f"[{'Ver / descargar MP4' if es else 'Watch / download MP4'}]({raw}) · [SRT](captions.srt) · [WebVTT](captions.vtt)",'']
        if status.get('url'):lines += [f"[{'Ver en TikTok' if es else 'Watch on TikTok'}]({status['url']})",'']
        elif status.get('status') in ['PUBLISHING','AWAITING_CONFIRMATION']:
            lines += [('TikTok está procesando esta publicación; todavía no hay un enlace público confirmado.' if es else 'TikTok is processing this post; a public link has not yet been confirmed.'),'']
        elif status.get('scheduled'):lines += [f"{'Programado en TikTok' if es else 'Scheduled on TikTok'}: **{status['scheduled']}** (America/Denver).",'']
        lines += [f"## {'La explicación y su alcance' if es else 'The finding and its scope'}",'']
        if n in lessons:
            lines += [x+'\n' for x in lessons[n]['explanation'][lang]]
        elif 3<=n<=8:
            companion=(c/'evidence'/f'federal-sources-{lang}.md').read_text('utf-8')
            section=re.search(r'^## (?:Part|Parte) '+f'{n:02}'+r'[^\n]*\n(.*?)(?=^## |\Z)',companion,re.M|re.S)
            assert section,(lang,n,'missing evidence section')
            prose=re.sub(r'\]\((?!https?://|#)([^)]+)\)',lambda q:'](../../evidence/'+q.group(1)+')',section.group(1).strip())
            lines += [prose,'']
        elif n==2:
            lines += [('Las leyes, la acusación, la sentencia y el lugar de encierro corresponden a decisiones distintas. La defensa representa a la persona acusada. En los casos federales, el juez impone la pena y la Oficina Federal de Prisiones designa el lugar de cumplimiento, según la ley. La detención migratoria de ICE es un proceso civil diferente. Ninguna de estas facultades demuestra por sí sola un motivo financiero ni que un funcionario conociera un contrato concreto.' if es else 'Law, charging, sentencing and placement are separate decisions. Defense counsel represents the accused. In federal cases, a judge imposes the sentence and the Bureau of Prisons designates the place of imprisonment under applicable law. ICE immigration detention is a separate civil process. These authorities alone establish neither a financial motive nor an official’s knowledge of a particular contract.'),'']
        else:
            seen=set()
            for s in f['scenes']:
                for sid in s['source_id']:
                    src=m['sources'][sid]
                    if sid in seen:continue
                    seen.add(sid)
                    if src.get('claim'):lines += [src['claim']+' '+src.get('limitations','')+' '+f"[Source: {sid}]({src['url']})",'']
            if es:lines += ['Las notas detalladas de los documentos originales pueden estar en inglés; la narración y la transcripción de esta parte están en español. [Guía federal en español](../../evidence/federal-sources-es.md).','']
        lines += [f"## {'Transcripción por escena' if es else 'Timecoded transcript'}",'']
        for s in f['scenes']:
            t=times.get(str(s['id']));at=(stamp(t['start'])+'–'+stamp(t['start']+t['dur'])) if t else ('Scene '+str(s['id']))
            lines += [f"### {at} · {s['head']}",'',s['speak'],'',f"**{'En pantalla' if es else 'On screen'}:** {s['body']}",'']
            if s.get('roster'):
                lines += [f"**{s.get('roster_title','Recorded votes')}**",'']+['- '+x for x in s['roster']]+['']
            lines += [' · '.join(f"[{sid}]({m['sources'][sid]['url']})" for sid in s['source_id']),'']
        lines += [f"## {'Fuentes de esta parte' if es else 'Sources for this lesson'}",'']
        for sid in dict.fromkeys(k for s in f['scenes'] for k in s['source_id']):
            s=m['sources'][sid];details=' · '.join(str(x) for x in [s.get('pages',s.get('page','')),s.get('date','')] if x)
            lines += [f"- **{sid}** — [{s['title']}]({s['url']})"+(' · '+details if details else '')]
        lines += ['',f"## {'Producción y acceso' if es else 'Production and accessibility'}",'',('Narración sintética, ilustraciones originales y subtítulos por frases. La traducción editorial no sustituye al documento original. Las cantidades son dólares estadounidenses.' if es else 'Synthetic narration, original schematic illustrations and phrase captions. Diagrams distinguish payments, ownership and decision-making. Amounts are U.S. dollars.'),'',f"[{'Registro de verificación' if es else 'Media verification'}](verification.json) · [{'Guion' if es else 'Scene script'}](scenes.json) · [SHA-256](../../release.json)",'']
        put(p/'README.md','\n'.join(lines))
    for lang in ['en','es']:
        es=lang=='es';items=[f for f in m['films'] if f['language']==lang]
        lines=[f"# {m['course_title'][lang]}",'',('**17 partes breves. Un recorrido desde el origen del negocio hasta el dinero y los controles.**' if es else '**17 short lessons. A sequence from the origins of the business to the money and the safeguards.**'),'',f"[{'Empieza por la parte 1' if es else 'Start at Part 1'}](01/README.md) · [{'English' if es else 'Español'}](../{'en' if es else 'es'}/README.md) · [TikTok]({TIKTOK})",'',('Cada parte responde una pregunta y muestra sus fuentes. Sigue el orden o elige un tema. Los documentos tienen fechas: las lecciones se agrupan por tema y jurisdicción.' if es else 'Each lesson answers one question and shows its sources. Follow the order or choose a topic. Records carry dates; the sequence groups them by subject and jurisdiction.'),'','| '+('Parte | Tema | Sección | Video |' if es else 'Part | Lesson | Section | Video |'),'| --- | --- | --- | --- |']
        for f in items:
            n=f['part'];status=posts.get(f['key'],{})
            video=f"[MP4]({RAW}course/{route(f)}/video.mp4)"
            if status.get('url'):video+=f" · [TikTok]({status['url']})"
            lines += [f"| {n}/17 | [{f['title']}]({n:02}/README.md) | {f['module']} | {video} |"]
        lines += ['',f"[{'Palabras claras' if es else 'Plain-language glossary'}](../GLOSSARY.md) · [{'Fuentes y documentos' if es else 'Sources and documents'}](../SOURCES.md) · [{'Estado de publicación' if es else 'Publication status'}](../PUBLICATION.md) · [{'Archivo principal' if es else 'Repository home'}](../../README.md)",'',('La narración es sintética. Las ilustraciones son diagramas originales; no muestran imágenes reales de los hechos. Los subtítulos se ajustan por frases, no por cada palabra.' if es else 'Narration is synthetic. Original illustrations are schematic, not footage of the events. Captions follow phrases rather than exact word-level alignment.'),'']
        put(c/lang/'README.md','\n'.join(lines))
    put(c/'README.md',f'''# Prison Money · Dinero y prisión

**Two coherent courses. 17 parts in each language.**

[**English — start the course**](en/README.md) · [**Español — empieza el curso**](es/README.md)

The course connects origins, public decisions, contracts, company payments, workers’ earnings and oversight through dated records. Five sections keep the legal processes and separate companies clear.

[Sources](SOURCES.md) · [Federal records and votes](evidence/federal-sources-en.md) · [State evidence and claims](evidence/state-sources-en.md) · [Publication status](PUBLICATION.md) · [File checksums](release.json)

[Original extended film — kept public]({ORIGINAL}) · [Earlier editions](../films/archive.md) · [TikTok]({TIKTOK}) · [Repository home](../README.md)

**Evidence cutoff:** December 3, 2026. Synthetic narration; original explanatory illustrations; English and Spanish captions. All amounts are U.S. dollars.
''')
    lines=['# TikTok publication status','',f"**Status last checked:** {pub.get('as_of','Not yet checked')}.",'','All 34 course videos are available in the GitHub course. This dated snapshot distinguishes confirmed public posts, posts being processed, and scheduled entries. Scheduled times use America/Denver (Mountain time).','','| Part | Language | Status | Date / link |','| --- | --- | --- | --- |']
    for f in m['films']:
        p=posts.get(f['key'],{});status=p.get('status','GitHub edition ready; TikTok not yet scheduled')
        link=f"[TikTok]({p['url']})" if p.get('url') else p.get('scheduled','—')
        lines += [f"| {f['part']}/17 | {f['language']} | {status} | {link} |"]
    lines+=['',f'[Original extended video — preserved publicly]({ORIGINAL}) · [Earlier film archive](../films/archive.md) · [Verified TikTok archive status](ARCHIVE.md)','', 'Eight older pending Spanish editions were changed to drafts so they would not interrupt this course. Nineteen superseded public editions were set to Only me; their underlying GitHub files and source pages remain available.','']
    put(c/'PUBLICATION.md','\n'.join(lines));js(c/'publication.json',pub)
    files=[]
    for p in sorted(c.rglob('*')):
        if p.is_file() and p.name!='release.json':files.append({'path':p.relative_to(c).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)})
    js(c/'release.json',{'schema':'prison-money-course-release/1','as_of':'2026-12-03','approved_script_sha256':SHA,'films':34,'parts_per_language':17,'files':files})
    print(json.dumps({'indexed':34,'release_files':len(files),'published':sum(bool(p.get('url')) for p in posts.values()),'scheduled':sum(p.get('status')=='SCHEDULED' for p in posts.values())}))

def verify(repo,prod,m):
    c=repo/'course';assert digest(c/'script.json')==SHA
    rel=read(c/'release.json');bad=[]
    for item in rel['files']:
        p=c/item['path'];assert p.exists() and digest(p)==item['sha256'],item['path']
        assert item['bytes']<99_000_000,item['path']
    for f in m['films']:
        p=c/route(f);r=read(p/'verification.json');assert r['full_decode_pass']
        assert r['film_sha256']==film_hash(f),(f['key'],'stale film revision')
        assert digest(p/'video.mp4')==r['video_sha256'];assert digest(p/'captions.srt')==r['srt_sha256']
        assert r['part']==f['part'] and r['total']==17
        assert 20<r['seconds']<90,(f['key'],r['seconds'])
    for p in list(c.rglob('*.md'))+[repo/'README.md',repo/'films/README.md',repo/'es/README.md']:
        text=p.read_text('utf-8')
        assert not re.search(r'[A-Z]:\\(?:Users|Work)\\|Outreach\.txt|creatorUserMail',text),str(p)
        for href in re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"',text):
            href=next(x for x in href if x).strip('<>');parts=urlsplit(href)
            if parts.scheme or href.startswith('#'):continue
            target=(p.parent/unquote(parts.path)).resolve()
            if not target.exists():bad.append((str(p.relative_to(repo)),href))
    assert not bad,bad
    print(json.dumps({'pass':True,'films':34,'linked_markdown_pages':len(list(c.rglob('*.md'))),'hashed_files':len(rel['files']),'max_video_seconds':max(read(c/route(f)/'verification.json')['seconds'] for f in m['films'])}))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--repo',required=True);a.add_argument('--production',required=True);a.add_argument('--phase',choices=['prepare','media','index','verify'],required=True);args=a.parse_args()
    repo=pathlib.Path(args.repo);prod=pathlib.Path(args.production)
    assert digest(prod/'script.json')==SHA,'Approved manifest changed'
    m=read(prod/'script.json');assert m['frozen'] and len(m['films'])==34
    {'prepare':prepare,'media':media,'index':indexes,'verify':verify}[args.phase](repo,prod,m)
