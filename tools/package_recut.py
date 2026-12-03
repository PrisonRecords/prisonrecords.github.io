"""Package the reviewed bilingual main film into the existing GitHub archive.

No network, account, git, or social actions. Existing files require the captured
preimage. Historical media and the prior Spanish release manifest are retained.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
from types import SimpleNamespace

OLD_COMMIT = '2e0cbf1ac0ed08e7595a8dae020484db67edfca3'
PUBLIC = 'cuts/main-20261202'
CHANNEL = 'https://www.tiktok.com/@nomoreprisonforpr'
GITHUB = 'https://github.com/PrisonRecords/prisonrecords.github.io'
RAW = 'https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/'
DOCS = ['README.md', 'films/README.md', 'es/README.md']

def sha(value):
    if isinstance(value, bytes):
        return hashlib.sha256(value).hexdigest()
    h = hashlib.sha256()
    with Path(value).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):
            h.update(block)
    return h.hexdigest()

def encoded(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8')

def load(path):
    return json.loads(Path(path).read_text('utf-8-sig'))

def stamp(seconds):
    n = math.floor(seconds)
    return f'{n//60}:{n%60:02}'

def runtime(seconds):
    return stamp(math.floor(seconds + .5))

def clean(text):
    return str(text).replace('|','\\|').replace('<','&lt;').replace('>','&gt;')

def mdlink(label,url):
    assert not any(c in url for c in '\n<>')
    return f'[{clean(label)}](<{url}>)'

def once(text, old, new):
    assert text.count(old)==1, ('Unexpected document structure',old)
    return text.replace(old,new,1)

def check_captions(path,rows):
    text = path.read_text('utf-8-sig').replace('\r\n','\n')
    blocks = re.split(r'\n\s*\n',text.strip())
    cues=[]
    def seconds(t):
        h,m,s=t.replace(',','.').split(':')
        return 3600*int(h)+60*int(m)+float(s)
    for b in blocks:
        lines=b.splitlines()
        for i,line in enumerate(lines):
            m=re.fullmatch(r'(\d\d:\d\d:\d\d[,.]\d{3}) --> (\d\d:\d\d:\d\d[,.]\d{3})',line)
            if m:
                cues.append((seconds(m[1]),seconds(m[2]),' '.join(' '.join(lines[i+1:]).split())))
    assert len(cues)==len(rows)
    for cue,row in zip(cues,rows):
        assert cue[2]==' '.join(row['speak'].replace('~',' ').split())
        assert abs(cue[0]-(row['start']+.18))<.0011
        assert abs(cue[1]-(row['start']+.18+row['narration_seconds']))<.0011
        assert cue[1]<=row['start']+row['dur']
    return cues

def film_page(film,rows,receipt,sources):
    es=film['key']=='es'
    prefix='../../' if es else '../'
    media=prefix+PUBLIC+'/'+film['key']
    page_other='../../films/main.md' if es else '../es/films/main.md'
    title=film['title']
    lines=['# '+title,'',
      mdlink('English version' if es else 'Versión en español',page_other)+' · '+mdlink('Archivo' if es else 'Archive',prefix+'README.md')+' · '+mdlink('TikTok',CHANNEL),'',
      ('**Nueva edición cronológica:** ' if es else '**New chronological edition:** ')+runtime(receipt['seconds'])+' · 24 '+('escenas' if es else 'scenes')+' · '+('narración sintética' if es else 'synthetic narration')+'.','',
      ('De los orígenes a las leyes, los aportes de campaña, los votos y los pagos entre empresas. Cada escena nombra sus fuentes y distingue los hechos de lo que sigue sin comprobarse.' if es else 'From the origins to the laws, campaign contributions, named votes and company payments. Each scene links its sources and separates documented facts from the remaining gaps.'),'',
      mdlink('Ver / descargar MP4' if es else 'Watch / download MP4', RAW+PUBLIC+'/'+film['key']+'.mp4'),'',
      mdlink('SRT',media+'.srt')+' · '+mdlink('WebVTT',media+'.vtt')+' · '+mdlink('Portada' if es else 'Cover',media+'.jpg'),'',
      f'<a href="{RAW+PUBLIC+"/"+film["key"]+".mp4"}"><img src="{media}.jpg" width="216" alt="{clean(title)}"></a>','',
      '## '+('Cómo leer este recorrido' if es else 'How to read the timeline'),'',
      ('Los partidos corresponden a la fecha de la actuación. Los pagos de Luisiana y el contrato de Georgia son registros distintos. Una participación societaria no prueba un pago al socio. Los aportes declarados no prueban que se comprara una ley. Las fuentes originales permanecen en su idioma original; esta traducción editorial no es oficial.' if es else 'Party labels refer to the date of the action. The Louisiana payment rules and Georgia contract structure are distinct records. An ownership share does not prove an owner distribution. Reported contributions do not prove that a law was purchased. Original source documents retain their original language.'),'',
      ('La voz es sintética (Kokoro ef_dora). Los subtítulos siguen la narración de cada escena; no están sincronizados palabra por palabra.' if es else 'The voice is synthetic (Kokoro af_heart). Captions follow each narrated scene; they are not timed word by word.'),'',
      mdlink('Votación completa: 13 sí y 26 no' if es else 'Full vote: 13 yeas and 26 nays',prefix+PUBLIC+'/vote-record.md')+' · '+mdlink('Registros de aportes y empresas' if es else 'Contribution and company records',prefix+PUBLIC+'/money-records.json')+' · '+mdlink('Guion bilingüe' if es else 'Bilingual script',prefix+PUBLIC+'/script.json'),'',
      '## '+('Transcripción y fuentes' if es else 'Transcript and sources'),'']
    for row in rows:
        lines += ['### '+stamp(row['start'])+' · '+clean(row['head']),'', '**'+clean(row['date'])+'**','']
        identity=' · '.join(row[k] for k in ['politician','party','action'] if row.get(k))
        if identity:lines += [clean(identity),'']
        lines += [clean(row['speak']),'']
        if row.get('vote_names'):
            lines += ['**'+clean(row['vote_heading'])+'**','', *['- '+clean(n) for n in row['vote_names']],'']
        for key in row['source_id']:
            s=sources[key]
            lines += [mdlink(s['title']+((' · '+s['page']) if s.get('page') else ''),s['url']),'']
        if row.get('note'):lines += [clean(row['note']),'']
    lines += ['## '+('Edición anterior y verificación' if es else 'Earlier edition and verification'),'',
      mdlink('Edición extensa anterior' if es else 'Earlier extended edition','feature.md')+' · '+mdlink('Archivos y SHA-256' if es else 'Files and SHA-256',prefix+PUBLIC+'/release.json'),'']
    return '\n'.join(lines).encode('utf-8')

def vote_page(votes):
    v=votes['barrow_amendment360_2024']
    lines=['# February 29, 2024: the Barrow amendment vote','',
      '**HB9 amendment 360: rejected, 13–26. No senators absent.**','',
      'Senator Regina Barrow (Democrat) proposed an exception to the new parole bar for specified victims of domestic or dating abuse imprisoned for an offense arising from self-defense against the perpetrator. It addressed parole eligibility, not automatic release. This was a different measure from the 2021 SB16 private-contract phaseout proposal.','',
      '**En español:** La enmienda 360 de Regina Barrow (demócrata) proponía una excepción a la nueva prohibición de libertad condicional para determinadas víctimas de violencia doméstica o de pareja condenadas por hechos derivados de defenderse del agresor. Se rechazó por 13 votos a favor y 26 en contra. No era una orden de liberación automática.','',
      mdlink('Amendment text / Texto',votes['sources']['barrow_amendment360_text'])+' · '+mdlink('Official roll call / Votación oficial',votes['sources']['barrow_amendment360_roll'])+' · '+mdlink('Historical party directory / Partidos en esa fecha',votes['sources']['senate_historical_parties']),'',
      'Party labels are those of the 2024 vote. Directory page numbers are one-based PDF pages.','']
    for label,key in [('Voted no / En contra — 26 Republicans','nays'),('Voted yes / A favor — 11 Democrats + 2 Republicans','yeas')]:
        lines += ['## '+label,'','| Senator / Senador | Party / Partido | Party-source PDF page |','| --- | --- | --- |']
        for p in v[key]:
            party='Republican / Republicano' if p['party_at_vote']=='Republican' else 'Democrat / Demócrata'
            lines.append(f'| {clean(p["name"])} | {party} | {p["party_source_pdf_page"]} |')
        lines.append('')
    lines += ['## The separate 2021 proposal / La propuesta distinta de 2021','',
      'Karen Carter Peterson (Democrat) authored SB16 to phase out covered private-prison contracts. Its official history records it as pending in Senate Judiciary B after consideration on May 18, 2021. The published records checked do not establish a named rejecting senator, a motion, or an individual rejection roll call. The film therefore does not invent a named blocker.','',
      mdlink('2021 SB16 history',votes['sources']['sb16_bill_history']),'',
      '[English film](../../films/main.md) · [Película en español](../../es/films/main.md)','']
    return '\n'.join(lines).encode('utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['root','repo','manifest','adapter','preimages','votes','money']:
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True)
    p.add_argument('--check-only',action='store_true')
    args=p.parse_args()
    assert sha(args.manifest)==args.manifest_sha256
    spec=importlib.util.spec_from_file_location('recut_adapter',args.adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    manifest=adapter.load_manifest(SimpleNamespace(manifest=args.manifest,manifest_sha256=args.manifest_sha256,phase='check'))
    assert manifest['frozen'] and {f['key'] for f in manifest['films']}=={'en','es'}
    preimages=load(args.preimages)
    payloads={}
    items={}
    for film in manifest['films']:
        key=film['key'];out=args.root/'video/explain'/('main-recut-20261202-'+key)
        rows=load(out/'timed.json');receipt=load(out/'render_receipt.json');graphics=load(out/'graphics-receipt.json')
        assert receipt['manifest_film_sha256']==sha(encoded(film))
        assert receipt['source_map_sha256']==film['source_map_sha256']
        assert receipt['language']==film['language'] and receipt['voice']==film['voice']['name']
        assert receipt['full_decode_pass'] and receipt['faststart'] and receipt['no_spend']
        assert (receipt['width'],receipt['height'],receipt['fps'],receipt['video_codec'],receipt['audio_codec'])==(1080,1920,24,'h264','aac')
        assert receipt['decoded_peak_db']<-.01 and receipt['scenes']==24 and len(rows)==24
        for a,b in zip(film['scenes'],rows):
            for k,v in a.items():assert b.get(k)==v,(key,a['id'],k)
        assert abs(sum(r['dur'] for r in rows)-receipt['seconds'])<.05
        assert check_captions(out/'captions.srt',rows)==check_captions(out/'captions.vtt',rows)
        expected_names=[n for r in film['scenes'] for n in r.get('vote_names',[])]
        displayed_names=[n['name'] for r in graphics['vote_displays'] for n in r['names']]
        assert len(expected_names)==26 and expected_names==displayed_names
        assert graphics['adapter_sha256']==sha(args.adapter)
        for original,ext in [('short.mp4','mp4'),('Cover.jpg','jpg'),('captions.srt','srt'),('captions.vtt','vtt')]:
            path=out/original
            assert 0<path.stat().st_size<95000000
            if ext=='mp4':assert sha(path)==receipt['video_sha256']
            if ext in {'srt','vtt'}:assert sha(path)==receipt[ext+'_sha256']
            payloads[PUBLIC+'/'+key+'.'+ext]=path
        page=('es/' if key=='es' else '')+'films/main.md'
        payloads[page]=film_page(film,rows,receipt,manifest['sources'])
        payloads[PUBLIC+'/'+key+'-render.json']=encoded(receipt)
        items[key]={'seconds':receipt['seconds'],'scenes':24,'mp4':PUBLIC+'/'+key+'.mp4','page':page,'video_sha256':receipt['video_sha256'],'voice':receipt['voice']}
    # Preserve the raw authoring manifest instead of serializing augmented rows.
    payloads[PUBLIC+'/script.json']=args.manifest
    votes=load(args.votes);votes['scope']='Primary-source companion to the chronological main film.'
    votes['sb16_2021'].pop('bounded_followup',None)
    votes['sb16_2021'].pop('video_duration_seconds',None)
    payloads[PUBLIC+'/votes.json']=encoded(votes)
    payloads[PUBLIC+'/vote-record.md']=vote_page(votes)
    money=load(args.money)
    public_money={k:money[k] for k in ['schema_version','page_number_convention','campaign_deduplication','donors','direct_advocacy','fee_and_owner_chain_2025','main_script_guidance']}
    public_money['sources']=[{k:v for k,v in s.items() if k not in {'local_pdf','page_extracts'}} for s in money['sources']]
    payloads[PUBLIC+'/money-records.json']=encoded(public_money)
    payloads['tools/render_recut.py']=args.adapter
    payloads['tools/package_recut.py']=Path(__file__).resolve()

    root=preimages['README.md']['content']
    root=once(root,'## Watch the investigation','## Watch the investigation\n\n**Start with the new chronological main film:** [English · '+runtime(items['en']['seconds'])+'](films/main.md) · [Español · '+runtime(items['es']['seconds'])+'](es/films/main.md). Names, parties, votes and company payments, in date order.\n\n[Full named vote](cuts/main-20261202/vote-record.md) · [Company and contribution records](cuts/main-20261202/money-records.json)')
    root=once(root,'| One More Day — full investigation |','| Earlier extended investigation |')
    root=once(root,'Las nueve películas, con narración y subtítulos en español','La nueva película principal y la serie completa, con narración y subtítulos en español')
    payloads['README.md']=root.encode('utf-8')
    catalog=preimages['films/README.md']['content']
    catalog=once(catalog,'Nine films; synthetic narration, timestamped transcripts, source links and captions. Two new shorts have original MP4 downloads in the repository. The other films link to existing TikTok posts.',
        'Start with the new chronological main film in English or Spanish. The earlier nine-film series remains available below. Synthetic narration, timestamped transcripts, primary sources and captions accompany the films.\n\n| New main film | Runtime | Video | Sources |\n| --- | --- | --- | --- |\n| English | '+runtime(items['en']['seconds'])+' | '+mdlink('MP4',RAW+PUBLIC+'/en.mp4')+' | [24 scenes, names and votes](main.md) |\n| Español | '+runtime(items['es']['seconds'])+' | '+mdlink('MP4',RAW+PUBLIC+'/es.mp4')+' | [24 escenas, nombres y votos](../es/films/main.md) |\n\n## Earlier films and supporting investigations')
    catalog=once(catalog,'| Who gets paid for one more day? |','| Earlier extended main: Who gets paid for one more day? |')
    payloads['films/README.md']=catalog.encode('utf-8')
    spanish=preimages['es/README.md']['content']
    spanish=once(spanish,'## Ver la serie','## Empieza por la nueva película principal\n\n**Una cronología más breve y directa:** '+runtime(items['es']['seconds'])+', 24 escenas. Orígenes, leyes, nombres, partidos, votos y pagos entre empresas.\n\n[Ver el video y sus fuentes](films/main.md) · '+mdlink('Descargar MP4',RAW+PUBLIC+'/es.mp4')+' · [English version](../films/main.md) · [Votación completa](../cuts/main-20261202/vote-record.md)\n\n## Serie anterior e investigaciones complementarias')
    spanish=once(spanish,'| ¿Quién cobra por un día más? |','| Edición extensa anterior: ¿Quién cobra por un día más? |')
    spanish=once(spanish,'[Archivos, duraciones y huellas SHA-256](source/release.json)',mdlink('Registro de la edición anterior y sus SHA-256',GITHUB+'/blob/'+OLD_COMMIT+'/es/source/release.json'))
    spanish+='\n[Guion bilingüe de la nueva edición](../cuts/main-20261202/script.json) · [Archivos y SHA-256 de la nueva edición](../cuts/main-20261202/release.json)\n\nLas huellas de la edición anterior describen los archivos del commit `'+OLD_COMMIT+'`; el índice actual incorpora la nueva película.\n'
    payloads['es/README.md']=spanish.encode('utf-8')

    files=[]
    for relative,value in sorted(payloads.items()):
        assert PurePosixPath(relative).as_posix()==relative and '..' not in PurePosixPath(relative).parts
        dest=args.repo/relative
        if relative in DOCS:
            assert sha(dest)==preimages[relative]['sha256'],('Existing document changed',relative)
        else:assert not dest.exists(),('New destination already exists',relative)
        if isinstance(value,Path):size=value.stat().st_size;digest=sha(value)
        else:size=len(value);digest=sha(value)
        assert 0<size<95000000
        files.append({'path':relative,'bytes':size,'sha256':digest})
    # Previous release remains an immutable historical record at its known commit.
    assert sha(args.repo/'es/source/release.json')==preimages['es/source/release.json']['sha256']
    release={'schema':'one-more-day-recut-publication/1','prior_commit':OLD_COMMIT,'manifest_sha256':args.manifest_sha256,
      'films':items,'files':files,'checksum_scope':'Files list covers the newly published artifacts and updated indexes, except this release.json.',
      'prior_spanish_release':{'commit':OLD_COMMIT,'path':'es/source/release.json','sha256':preimages['es/source/release.json']['sha256']},
      'checks':{'render_manifest_match':True,'full_decode':True,'caption_text_and_timing':True,'all_26_nays_visible':True,'original_extended_media_retained':True,'no_spend':True},
      'source_notes':'Historical party labels; four selected 2023 company contributions total $20,000; three selected 2024–25 LaSalle Management contributions total $17,000. No proved purchased law or final owner payout.'}
    payloads[PUBLIC+'/release.json']=encoded(release)
    assert not (args.repo/PUBLIC/'release.json').exists()
    report={'files':len(payloads),'checksummed_bytes':sum(x['bytes'] for x in files),'films':items,'updated_documents':DOCS}
    if args.check_only:
        print(json.dumps({'phase':'check',**report}));return
    # All validation and existing-file comparisons finish before the first write.
    for relative,value in payloads.items():
        dest=args.repo/relative;dest.parent.mkdir(parents=True,exist_ok=True)
        tmp=dest.with_name(dest.name+'.recut-writing')
        with tmp.open('xb') as target:
            if isinstance(value,Path):
                with value.open('rb') as src:shutil.copyfileobj(src,target)
            else:target.write(value)
        if relative in DOCS:assert sha(dest)==preimages[relative]['sha256']
        else:assert not dest.exists()
        tmp.replace(dest)
    for f in files:assert sha(args.repo/f['path'])==f['sha256']
    print(json.dumps({'phase':'packaged',**report}))

if __name__=='__main__':main()
