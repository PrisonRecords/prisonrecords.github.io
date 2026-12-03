"""Build a portable, verified snapshot without changing the open map."""
import hashlib,json,sys,os,shutil,tempfile,zipfile
from pathlib import Path
from export_diagram import export_diagram
ROOT=Path(__file__).resolve().parent
WORK=ROOT/"Working map.json"
PORTABLE=True
BUILD=ROOT
RUNTIME=ROOT/"runtime"
def encode(v):return json.dumps(v,ensure_ascii=False,indent=2).encode("utf8")
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(path):
    f=(ROOT/path).resolve()
    if not f.is_relative_to(ROOT) or not f.is_file():raise ValueError("Missing or invalid local source: "+str(path))
    return f
def pack(dst):
    if dst.suffix.lower()!='.zip':raise ValueError('Choose a ZIP file.')
    saved=WORK.read_bytes()
    board=json.loads(saved)
    origin=board.pop('origin','')
    secret=origin.split('/s/')[-1].encode() if '/s/' in origin else None
    catalog=json.loads((ROOT/'attachments.json').read_bytes())
    known={m['path']:m for m in catalog.values()}
    for name,s in board.pop('atlas_sources',{}).items():
        known.setdefault(name,dict(path=name,sha256=s['sha256'],source_url=s['url'],source_title=s['title'],locator=s['locator'],page_map=s.get('page_map'),original_sha256=s.get('original_sha256')))
    for sub in ['ruston','interstate','governors']:
        for c in (ROOT/sub).rglob('cases.json'):
            for item in json.loads(c.read_bytes()):
                for s in item['sources']:
                    known.setdefault(s['path'],dict(path=s['path'],sha256=s['sha256'],source_url=s['url'],source_title=s['title'],locator=s['locator'],page_map=s.get('page_map'),original_sha256=s.get('original_sha256')))
    att={}
    for record in board['cards']+board['connections']:
        for ref in record.get('pdfs',[]):
            name=catalog.get(ref['href'],{}).get('path',ref['href'])
            name=safe(name).relative_to(ROOT).as_posix()
            ref['href']=name
            att[name]=known.get(name,dict(path=name,source_title=ref['title']))
    ledger='interstate/registers/ledger.json'
    book=json.loads(safe(ledger).read_bytes())
    for key,info in book['pages'].items():
        name='interstate/registers/row%d.pdf'%int(key)
        att[name]=dict(path=name,sha256=info['single_page_sha256'],source_url=info['url'],page_map={str(info['original_page']):1},original_sha256=info['sha256'])
    if not (RUNTIME/'pythonw.exe').is_file():raise ValueError("Portable runtime missing.")
    manifest={}
    with tempfile.TemporaryDirectory(dir=BUILD,prefix='build-') as tmp:
        archive=Path(tmp)/'snapshot.zip'
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            def add(n,b):
                if n in manifest:raise ValueError("Duplicate export path "+n)
                if secret and secret in b:raise ValueError("Private share key in "+n)
                manifest[n]=sha(b)
                z.writestr(zipfile.ZipInfo('Legal Map/'+n),b,compress_type=zipfile.ZIP_DEFLATED)
            for name,m in att.items():
                b=safe(name).read_bytes()
                if b'%PDF-' not in b[:1024] or not name.endswith('.pdf'):raise ValueError('Invalid PDF '+name)
                if m.get('sha256') and sha(b)!=m['sha256']:raise ValueError('Source changed: '+name)
                m['sha256']=sha(b)
                add(name,b)
            for name in sorted({c["portrait"] for c in board["cards"] if c.get("portrait")}):
                if not name.startswith('portraits/') or '..' in name or not name.endswith('.png'):raise ValueError('Invalid portrait')
                add(name,safe(name).read_bytes())
            if any(n['id']=='atlas-TX-accounts' for n in board['cards']):
                add('ledger.jsonl',safe('ledger.jsonl').read_bytes())
            for name in ['editor.py','comparison.py','router.py','register_view.py','canvas.py','export_diagram.py','pack_map.py',ledger,
                         'ruston/federal/allocation.json','interstate/tx/roster.json']:
                b=safe(name).read_bytes()
                add(name,b)
            for name in ('Legal Map.exe','launch.cs'):
                add(name,(BUILD/name).read_bytes())
            for f in RUNTIME.rglob('*'):
                if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':
                    add('runtime/'+f.relative_to(RUNTIME).as_posix(),f.read_bytes())
            add('Working map.json',encode(board))
            add('attachments.json',encode(att))
            diagram=Path(tmp)/'Legal Map.drawio'
            export_diagram(board,diagram,att,relative=True)
            add(diagram.name,diagram.read_bytes())
            from editor import slice_route
            for name in ('State ring','All state clusters'):
                if name in board.get('routes',{}):
                    export_diagram(slice_route(board,board['routes'][name]),diagram,att,relative=True)
                    add(name+'.drawio',diagram.read_bytes())
            add('START HERE.txt',b"""LEGAL MAP  |  Windows x64

Extract the entire ZIP to a writable folder. Double-click Legal Map.exe.
Python and Qt are included. Local sources open in your default PDF app.
Only Web links need an internet connection.

Double-click a state to explore it. Ring returns to the overview.
Compare searches sourced findings and names across the eight profiles.
Select a card and press Ctrl+T to trace its connections. Click a line
to inspect it. Orange dashed lines mark unresolved relationships.
Choose Full map or a focused view from the toolbar.

Edits save to Working map.json beside the program. Use Map > Save
standalone ZIP as to create a new snapshot. This copy does not sync
with the original. Extract future versions into a different folder.

Legal Map.drawio and manifest.json describe the copy at export time.
The archive includes linked PDFs, including excerpts and marked
transcriptions. It omits unrelated research, backups and the original
read-only share link. Keep this private. The ZIP is not encrypted.
""")
            z.writestr(zipfile.ZipInfo('Legal Map/manifest.json'),encode(dict(cards=len(board['cards']),connections=len(board['connections']),pdfs=len(att),sha256=manifest)),compress_type=zipfile.ZIP_DEFLATED)
        if archive.stat().st_size>150_000_000:raise ValueError('Export exceeds the 150 MB limit.')
        with zipfile.ZipFile(archive) as z:
            for name,h in manifest.items():
                if sha(z.read('Legal Map/'+name))!=h:raise ValueError('Export mismatch: '+name)
        with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False,suffix='.tmp') as f:target=Path(f.name)
        try:
            shutil.copyfile(archive,target)
            if sha(archive.read_bytes())!=sha(target.read_bytes()):raise ValueError('Copy mismatch')
            if WORK.read_bytes()!=saved:raise ValueError('The map changed during export. Run ZIP export again.')
            os.replace(target,dst)
        finally:target.unlink(missing_ok=True)
        print(len(att),len(manifest),dst.stat().st_size)
if __name__=='__main__':pack(Path(sys.argv[1]).resolve())
