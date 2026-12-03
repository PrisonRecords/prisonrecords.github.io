"""Build Spanish editions with the installed, offline One More Day tools.

No package installation, network call, English-source mutation, or publication.
All generated media and receipts stay in video/explain/es-<film key>.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import textwrap
import time
import wave

sys.dont_write_bytecode = True
SCHEMA = 'one-more-day-spanish/1'
OWNER = 'one-more-day-spanish-renderer/1'
EXPECTED_COUNTS = {
    'feature': 56, 'money-fee': 5, 'union-quarter': 7,
    'money-quick': 5, 'money': 23, 'ethics-quick': 6,
    'ethics': 18, 'history-quick': 5, 'history': 21,
}
SOURCE_HASHES = {
    'video/explain/build.py': 'f1cb229d4c7ebc0f3f38f6bd621edc7aa487006220c99577bdb46200a8486184',
    'video/explain/render.py': 'f8d20c90f7cb8b991fd14e0874cb777261bcc2b5f8acfc28861b694d32690a65',
    'video/explain/icons.py': '7dc8491851a3d83bed930e0fc2d3436b13d92ecadb9bfd069352eeab0bf1e3ea',
    'video/shorts/base.py': '4c8262700a930f8cb9c45f72fb9f4d2f22e97ccbfac7b5ab35f51ee325d0d450',
    'video/shorts/render.py': 'e1d290bc01a5c7f865788e1e63f2db511e9ab10926c0ae5b55003f2dfd82e3db',
}
DEFAULT_GRAPHICS_PYTHON = Path(os.environ.get('ONE_MORE_DAY_GRAPHICS_PYTHON', sys.executable))
DEFAULT_QT_PYTHON = Path(os.environ.get('ONE_MORE_DAY_QT_PYTHON', sys.executable))
SHORT_KEYS = {'money-fee', 'union-quarter', 'money-quick', 'ethics-quick', 'history-quick'}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')


def write_json(path: Path, value) -> None:
    payload = json_bytes(value)
    temporary = path.with_name(path.name + '.writing')
    with temporary.open('wb') as f:
        f.write(payload)
    temporary.replace(path)


def replace_once(code: str, before: str, after: str, *, count: int = 1) -> str:
    found = code.count(before)
    if found != count:
        raise RuntimeError(f'Expected {count} source occurrence(s), found {found}: {before!r}')
    return code.replace(before, after)


def film_digest(film: dict) -> str:
    return hashlib.sha256(json_bytes(film)).hexdigest()


def infer_root() -> Path:
    for candidate in Path(__file__).resolve().parents:
        if (candidate / 'video/explain/build.py').is_file():
            return candidate
    raise RuntimeError('Pass --root with the existing PRISON_FOR_MONEY directory.')


def assert_sources(root: Path, manifest: dict) -> None:
    assert manifest.get('schema') == SCHEMA
    assert manifest.get('language') == 'es'
    voice = manifest.get('voice', {})
    assert voice == {'name': 'ef_dora', 'language': 'es', 'speed': 1.03}, voice
    films = manifest.get('films', [])
    assert len(films) == 9 and {f['key'] for f in films} == set(EXPECTED_COUNTS)
    for relative, expected in SOURCE_HASHES.items():
        actual = digest(root / relative)
        assert actual == expected, f'Production dependency changed: {relative}: {actual}'
    for film in films:
        key = film['key']
        expected_source = 'money-union-quarter' if key == 'union-quarter' else key
        assert film['source_dir'] == expected_source
        source = root / 'video/explain' / expected_source / 'timed.json'
        assert digest(source) == film['source_sha256'], f'English source changed: {key}'
        original = json.loads(source.read_text('utf-8-sig'))
        rows = film['scenes']
        assert len(rows) == len(original) == EXPECTED_COUNTS[key]
        assert [r['index'] for r in rows] == list(range(len(rows))), key
        for i, (row, old) in enumerate(zip(rows, original)):
            for field in ('head', 'body', 'art', 'cite', 'url'):
                assert isinstance(row.get(field), str) and row[field], (key, i, field)
            petition_link_repaired = (
                row.get('original_url') == old['url']
                and 'dropbin.net' in old['url']
                and row['url'] == 'https://github.com/PrisonRecords/prisonrecords.github.io/blob/main/Petition.pdf'
            )
            assert row['url'] == old['url'] or petition_link_repaired, (key, i, 'source URL changed')
            a, b = old['art'].split('|'), row['art'].split('|')
            assert len(a) == len(b) and a[0] == b[0], (key, i, 'art structure')
            if a[0] == 'clip':
                assert a == b, (key, i, 'evidence crop changed')
            elif a[0] == 'seats':
                assert a[1] == b[1], (key, i, 'seat counts changed')
            elif len(a) > 2:
                assert len(a) == 5 and (a[2], a[3]) == (b[2], b[3]), (key, i, 'art tokens')
            if 'sources' in old:
                assert row.get('sources') == old['sources'], (key, i, 'source list changed')


def output_path(root: Path, film: dict) -> Path:
    return root / 'video/explain' / ('es-' + film['key'])


def prepare_output(root: Path, film: dict) -> Path:
    out = output_path(root, film)
    marker = out / 'spanish-owner.json'
    if out.exists():
        if not marker.is_file():
            assert not any(out.iterdir()), f'Unowned nonempty output directory: {out}'
        else:
            existing = json.loads(marker.read_text('utf-8'))
            assert existing.get('owner') == OWNER and existing.get('key') == film['key']
    else:
        out.mkdir()
    write_json(marker, {
        'owner': OWNER, 'key': film['key'],
        'manifest_film_sha256': film_digest(film),
        'english_source_sha256': film['source_sha256'],
    })
    write_json(out / 'final.json', film['scenes'])
    return out


def read_timed(root: Path, film: dict) -> tuple[Path, list[dict]]:
    out = output_path(root, film)
    marker = json.loads((out / 'spanish-owner.json').read_text('utf-8'))
    assert marker['owner'] == OWNER and marker['key'] == film['key']
    assert marker['manifest_film_sha256'] == film_digest(film)
    metadata = json.loads((out / 'voice-receipt.json').read_text('utf-8'))
    assert metadata['manifest_film_sha256'] == film_digest(film), 'Regenerate narration after editing translation.'
    rows = json.loads((out / 'timed.json').read_text('utf-8'))
    assert len(rows) == EXPECTED_COUNTS[film['key']]
    t = 0.0
    for r in rows:
        assert abs(r['start'] - t) < 1e-7
        assert re.fullmatch(r'[a-f0-9]{32}\.wav', r['wav'])
        assert (out / r['wav']).is_file()
        t += r['dur']
    return out, rows


def normalize_spanish(text: str) -> str:
    """Spoken Spanish; display copy and amounts remain untouched in the manifest."""
    from num2words import num2words

    def say_int(n: int) -> str:
        return num2words(n, lang='es')

    def before_noun(n: int) -> str:
        words = say_int(n)
        if words.endswith('veintiuno'):
            return words[:-9] + 'veintiún'
        if words.endswith('uno'):
            return words[:-3] + 'un'
        return words

    number = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'

    def decimal_words(token: str) -> str:
        whole, separator, fractional = token.replace(',', '').partition('.')
        words = say_int(int(whole))
        if separator and int(fractional):
            words += ' punto ' + ' '.join(say_int(int(c)) for c in fractional)
        return words

    def money(match: re.Match) -> str:
        amount = match.group(1).replace(',', '')
        scale = match.group(2)
        if scale:
            scale = {'million': 'millones', 'billion': 'mil millones', 'millón': 'millones'}.get(scale, scale)
            return decimal_words(amount) + ' ' + scale + ' de dólares'
        whole, separator, fractional = amount.partition('.')
        value = int(whole)
        result = before_noun(value) + (' dólar' if value == 1 else ' dólares')
        if separator:
            assert len(fractional) <= 2, f'Currency has more than two decimals: {match.group(0)}'
            cents = int(fractional.ljust(2, '0'))
            if cents:
                result += ' con ' + before_noun(cents) + (' centavo' if cents == 1 else ' centavos')
        return result

    s = text.replace('~', ' ').replace('\u00a0', ' ')
    s = re.sub(r'\bL\s+L\s+C\b', 'ele ele ce', s)
    s = re.sub(r'\$(' + number + r')(?:\s+(mil millones|millones|millón|million|billion))?', money, s)
    s = re.sub(r'(' + number + r')\s*%', lambda m: decimal_words(m[1]) + ' por ciento', s)
    s = re.sub(r'\b(\d{1,2}):(\d{2})\b', lambda m: say_int(int(m[1])) + ' minutos y ' + say_int(int(m[2])) + ' segundos', s)
    for old, new in (
        ('EE. UU.', 'Estados Unidos'), ('EE.UU.', 'Estados Unidos'),
        ('U.S.', 'Estados Unidos'), ('LaSalle', 'La Salle'), ('CoreCivic', 'Core Civic'),
        ('Corrections VI', 'Corrections seis'), ('R.S.', 'estatutos revisados'),
        ('§§', 'secciones '), ('§', 'sección '), ('×', ' por '), ('=', ' igual a '), ('&', ' y '),
    ):
        s = s.replace(old, new)
    for acronym, spoken in {
        'LLC': 'ele ele ce', 'LP': 'ele pe', 'MTC': 'eme te ce', 'CCA': 'ce ce a',
        'GEO': 'Geo', 'BOP': 'be o pe', 'PAC': 'pe a ce', 'ICE': 'i ce e',
        'HB': 'hache be', 'SB': 'ese be', 'FY': 'año fiscal',
    }.items():
        s = re.sub(r'\b' + acronym + r'\b', spoken, s)
    s = re.sub(r'(?<=\d)[–—-](?=\d)', ' a ', s)
    s = re.sub(r'(?<![\w])' + number + r'(?![\w])', lambda m: decimal_words(m[0]), s)
    return re.sub(r'\s+', ' ', s).strip()


def voice_phase(root: Path, manifest: dict, films: list[dict], time_budget: float = 0) -> dict:
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro

    started = time.monotonic()
    deadline = started + time_budget if time_budget > 0 else None
    explain = root / 'video/explain'
    engine = Kokoro(str(explain / 'kokoro-v1.0.onnx'), str(explain / 'voices-v1.0.bin'))
    cfg = manifest['voice']
    for film in films:
        out = prepare_output(root, film)
        rows, t = [], 0.0
        for i, source in enumerate(film['scenes']):
            row = {k: v for k, v in source.items() if k not in {'wav', 'start', 'dur', 'narration_seconds', 'narration_text'}}
            spoken = normalize_spanish(row.get('speak') or row['body'])
            identity = {'normalization': 'es/1', 'voice': cfg, 'text': spoken}
            filename = hashlib.sha256(json_bytes(identity)).hexdigest()[:32] + '.wav'
            wav = out / filename
            if not wav.exists():
                if deadline is not None and time.monotonic() >= deadline:
                    pending = {'phase': 'voice', 'pending': True, 'film': film['key'], 'next_scene': i + 1, 'cached_scenes_in_film': len(rows), 'elapsed_seconds': round(time.monotonic() - started, 2)}
                    print(json.dumps(pending, ensure_ascii=False), flush=True)
                    return pending
                samples, rate = engine.create(spoken, voice=cfg['name'], speed=cfg['speed'], lang=cfg['language'])
                assert rate == 24000 and np.isfinite(samples).all()
                active = np.where(np.abs(samples) > 0.005)[0]
                assert len(active) and np.max(np.abs(samples)) > 0.05, (film['key'], i, 'silent voice')
                samples = samples[max(0, int(active[0]) - 1700):min(len(samples), int(active[-1]) + 2400)]
                peak = float(np.max(np.abs(samples)))
                if peak > 0.95:
                    samples = samples * (0.95 / peak)
                assert np.max(np.abs(samples)) < 1.0, (film['key'], i, 'clipped TTS')
                sf.write(str(wav), samples, rate, subtype='PCM_16')
            info = sf.info(str(wav))
            assert info.samplerate == 24000 and info.channels == 1 and info.duration > 0
            duration = max(3.5, math.ceil((info.duration + 0.48) * 2) / 2)
            row.update(wav=filename, start=t, dur=duration, narration_seconds=info.duration, narration_text=spoken)
            rows.append(row)
            t += duration
            print(json.dumps({'phase': 'voice', 'film': film['key'], 'scene': i + 1, 'of': len(film['scenes']), 'speech_seconds': round(info.duration, 3)}, ensure_ascii=False), flush=True)
        write_json(out / 'timed.json', rows)
        write_json(out / 'voice-receipt.json', {
            'manifest_film_sha256': film_digest(film), 'english_source_sha256': film['source_sha256'],
            'voice': cfg, 'seconds': t, 'scenes': len(rows), 'synthetic_narration': True,
            'no_spend': True, 'timed_json_sha256': digest(out / 'timed.json'),
        })

    return {'phase': 'voice', 'pending': False, 'films_completed': len(films), 'elapsed_seconds': round(time.monotonic() - started, 2)}


def genre(key: str) -> str:
    if key == 'feature':
        return 'feature'
    if key == 'union-quarter':
        return 'money'
    return key.split('-')[0]


def graphics_phase(root: Path, films: list[dict]) -> None:
    explain = root / 'video/explain'
    sys.path.insert(0, str(explain))
    original = (explain / 'build.py').read_text('utf-8')
    split = 'for name in sys.argv[1:]:'
    assert original.count(split) == 1
    code = original.split(split)[0]
    palette_line = "yellow,blue,title={'ethics':('#e6ff48','#342e9b','LOUISIANA  /  ETHICS'),'history':('#ffc05c','#633332','PRIVATE PRISONS  /  HISTORY'),'money':('#74ffda','#00565c','PRISON ACCOUNTS  /  MONEY')}[name]"
    code = replace_once(code, palette_line, 'yellow,blue,title=SPANISH_PALETTES[name]')
    code = replace_once(code, "order={'ethics':['GA','LA'],'money':['FL','TX'],'history':['TN','GA']}[name]", 'order=SPANISH_MUSIC[name]')
    code = replace_once(code, " if name=='landry':\n  a=portrait('LA',w-22)", " if name=='reagan':\n  im=Image.open('video/explain/reagan.jpg')\n  a=ImageOps.expand(ImageOps.fit(im,(w-8,w-8),centering=(.5,.18)),6,'#ff6969')\n elif name in people:\n  a=portrait(name,w-15)\n elif name=='landry':\n  a=portrait('LA',w-22)")
    code = replace_once(code, "  src(r['cite'])", "  src(r['cite'])\n  spanish_overlays(r, name)")
    palettes = {
        'feature': ('#ffda4e', '#163c73', 'UN DÍA MÁS · ESPAÑOL'),
        'ethics': ('#e6ff48', '#342e9b', 'UN DÍA MÁS · ESPAÑOL'),
        'history': ('#ffc05c', '#633332', 'UN DÍA MÁS · ESPAÑOL'),
        'money': ('#74ffda', '#00565c', 'UN DÍA MÁS · ESPAÑOL'),
    }
    music = {'feature': ['TX', 'TN', 'GA', 'LA', 'FL', 'TN'], 'ethics': ['GA', 'LA'], 'money': ['FL', 'TX'], 'history': ['TN', 'GA']}
    for film in films:
        out, rows = read_timed(root, film)
        name = out.name
        env = {
            '__file__': str(explain / 'build.py'), '__name__': '__spanish_graphics__',
            'SPANISH_PALETTES': {name: palettes[genre(film['key'])]},
            'SPANISH_MUSIC': {name: music[genre(film['key'])]},
        }
        exec(compile(code, str(explain / 'build.py'), 'exec'), env)

        def overlays(row, output_name):
            put, label, sticker = env['put'], env['label'], env['sticker']
            chalk, yellow, ink = env['chalk'], env['yellow'], env['ink']
            if row.get('chapter'):
                put(label(row['chapter'], 25, chalk, 795, 'seguisb'), 76, 144, 0, 'up')
            if row['art'].startswith('clip|'):
                put(label('DOCUMENTO ORIGINAL EN INGLÉS', 24, chalk, 795, 'seguisb'), 76, 844, 0, 'up')
            flag = row.get('flag', '')
            if film['key'] == 'money-fee':
                flag = 'JURISDICCIÓN · SIN FALLO DE RESPONSABILIDAD'
            if flag:
                put(sticker(flag, 33 if row.get('hypothetical') else 28, ink, yellow, w=798, pad=14, font='segoeuib'), 76, 1450, 0, 'up')
            put(label('VOZ SINTÉTICA · FUENTES EN GITHUB', 25, chalk, 798, 'seguisb'), 76, 1530, 0, 'up')

        env['spanish_overlays'] = overlays
        if film['key'] == 'feature':
            env['texture'] = lambda image, grain=0: image
        env['graphics'](name)
        env['mix'](name)
        from scipy.io import wavfile
        import numpy as np
        rate, mixed = wavfile.read(out / 'mix.wav')
        peak = float(np.max(np.abs(mixed.astype('float64') / 32768.0)))
        assert rate == 48000 and mixed.ndim == 2 and mixed.shape[1] == 2 and peak < 0.96
        assert abs(len(mixed) / rate - sum(r['dur'] for r in rows)) < 0.0001
        write_json(out / 'graphics-receipt.json', {
            'manifest_film_sha256': film_digest(film), 'timed_json_sha256': digest(out / 'timed.json'),
            'mix_sha256': digest(out / 'mix.wav'), 'seq_sha256': digest(out / 'seq.json'),
            'mix_peak': peak, 'audio_hz': rate, 'channels': 2,
        })
        print(json.dumps({'phase': 'graphics', 'film': film['key'], 'mix_peak': peak}), flush=True)


def qt_phase(root: Path, films: list[dict], phase: str) -> None:
    for film in films:
        out, rows = read_timed(root, film)
        graphics = json.loads((out / 'graphics-receipt.json').read_text('utf-8'))
        assert graphics['manifest_film_sha256'] == film_digest(film)
        assert graphics['timed_json_sha256'] == digest(out / 'timed.json')
        assert graphics['seq_sha256'] == digest(out / 'seq.json') and graphics['mix_sha256'] == digest(out / 'mix.wav')
        code = (root / 'video/shorts/render.py').read_text('utf-8')
        crf, video_rate, audio_rate = ('23', '620k', '128k') if film['key'] == 'feature' else (('21', '1600k', '160k') if film['key'] in SHORT_KEYS else ('23', '1000k', '144k'))
        substitutions = [
            ("Path('video/shorts')", "Path('video/explain')"),
            ('if i<5 else', 'if i<len(seq)-1 else'),
            ('*794/30', '*794/sum(x["dur"] for x in seq)'),
            ('1200,356,QImage', '1200,356*math.ceil(len(seq)/6),QImage'),
            (';p=QPainter(sh)', ';sh.fill(0);p=QPainter(sh)'),
            ("str(P.parent/'music'/(st+'.wav'))", "str(P/'mix.wav')"),
            ("range(s['dur']*30)", "range(round(s['dur']*24))"),
            ('frame(i,n/30)', 'frame(i,n/24)'),
            ("'-r','30'", "'-r','24'"),
            ("'17','-g','60'", f"'{crf}','-maxrate','{video_rate}','-bufsize','3500k','-g','72'"),
            ("'256k'", repr(audio_rate)),
        ]
        for before, after in substitutions:
            code = replace_once(code, before, after)
        argv = sys.argv
        sys.argv = [str(root / 'video/explain/render.py'), out.name] + (['--preview'] if phase == 'preview' else [])
        env = {'__file__': str(root / 'video/explain/render.py'), '__name__': '__spanish_qt__'}
        try:
            exec(compile(code, str(root / 'video/explain/render.py'), 'exec'), env)
            if phase == 'preview':
                image = env['frame'](0, min(3.1, rows[0]['dur'] - 0.1))
                assert image.save(str(out / 'first-frame.png'))
                # This installed Qt runtime provides PNG but may omit the JPEG plugin.
                assert image.save(str(out / 'Cover.png'))
                assert env['sh'].save(str(out / 'check.png'))
                for stem in ('Cover', 'check'):
                    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out / (stem + '.png')), '-frames:v', '1', '-q:v', '2', str(out / (stem + '.jpg'))], check=True)
                write_json(out / 'preview-receipt.json', {
                    'manifest_film_sha256': film_digest(film), 'seq_sha256': digest(out / 'seq.json'),
                    'cover_sha256': digest(out / 'Cover.jpg'), 'contact_sha256': digest(out / 'check.jpg'),
                })
            else:
                write_json(out / 'encode-receipt.json', {
                    'manifest_film_sha256': film_digest(film),
                    'timed_json_sha256': digest(out / 'timed.json'), 'seq_sha256': digest(out / 'seq.json'),
                    'mix_sha256': digest(out / 'mix.wav'), 'video_sha256': digest(out / 'short.mp4'),
                    'fps': 24, 'video_maxrate': video_rate, 'audio_bitrate': audio_rate,
                })
        finally:
            sys.argv = argv
        print(json.dumps({'phase': phase, 'film': film['key']}), flush=True)


def stamp(seconds: float, separator: str = '.') -> str:
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    whole, ms = divmod(ms, 1000)
    return f'{hours:02}:{minutes:02}:{whole:02}{separator}{ms:03}'


def captions(out: Path, film: dict, rows: list[dict]) -> dict:
    srt, vtt = [], ['WEBVTT', '']
    transcript = [film['title'], 'UN DÍA MÁS · ESPAÑOL', '',
                  'Narración sintética: Kokoro, voz ef_dora. Subtítulos por escena, no sincronizados palabra por palabra.',
                  'Los documentos fuente conservan su idioma original. Las explicaciones y notas están traducidas al español.', '']
    final_end = 0.0
    for n, row in enumerate(rows, 1):
        with contextlib.closing(wave.open(str(out / row['wav']), 'rb')) as wav:
            assert wav.getframerate() == 24000 and wav.getnchannels() == 1
            spoken_seconds = wav.getnframes() / wav.getframerate()
        start, end = row['start'] + 0.18, row['start'] + 0.18 + spoken_seconds
        assert start >= final_end and end <= row['start'] + row['dur'] - 0.01
        assert abs(spoken_seconds - row['narration_seconds']) < 0.0001
        final_end = end
        text = (row.get('speak') or row['body']).replace('~', ' ').strip()
        text = '\n'.join(textwrap.wrap(text, width=52, break_long_words=False, break_on_hyphens=False))
        srt.extend([str(n), f'{stamp(start, ",")} --> {stamp(end, ",")}', text, ''])
        vtt.extend([str(n), f'{stamp(start)} --> {stamp(end)}', text, ''])
        transcript.extend([f'{stamp(row["start"])} · {row["head"].replace("~", " ")}',
                           row.get('speak') or row['body'], 'Fuente: ' + row['cite'], row['url']])
        if row.get('note'):
            transcript.append('Nota: ' + row['note'])
        for url in row.get('sources', []):
            if isinstance(url, str) and url not in transcript[-5:]:
                transcript.append(url)
        transcript.append('')
    (out / 'captions.srt').write_text('\n'.join(srt) + '\n', encoding='utf-8')
    (out / 'captions.vtt').write_text('\n'.join(vtt) + '\n', encoding='utf-8')
    (out / 'Narration.txt').write_text('\n'.join(transcript) + '\n', encoding='utf-8')
    return {'caption_cues': len(rows), 'last_caption_end': final_end,
            'srt_sha256': digest(out / 'captions.srt'), 'vtt_sha256': digest(out / 'captions.vtt')}


def has_faststart(path: Path) -> bool:
    positions = {}
    size = path.stat().st_size
    with path.open('rb') as f:
        while f.tell() + 8 <= size:
            start = f.tell()
            length, kind = struct.unpack('>I4s', f.read(8))
            if length == 1:
                length = struct.unpack('>Q', f.read(8))[0]
            elif length == 0:
                length = size - start
            assert length >= 8 and start + length <= size, 'Invalid MP4 atom'
            positions.setdefault(kind.decode('ascii', 'replace'), start)
            f.seek(start + length)
    return 'moov' in positions and 'mdat' in positions and positions['moov'] < positions['mdat']


def verify_phase(root: Path, films: list[dict]) -> None:
    for film in films:
        out, rows = read_timed(root, film)
        video = out / 'short.mp4'
        encoded = json.loads((out / 'encode-receipt.json').read_text('utf-8'))
        video_hash = digest(video)
        assert encoded['manifest_film_sha256'] == film_digest(film)
        for filename, field in [('short.mp4', 'video_sha256'), ('timed.json', 'timed_json_sha256'), ('seq.json', 'seq_sha256'), ('mix.wav', 'mix_sha256')]:
            assert digest(out / filename) == encoded[field], (film['key'], filename, 'encode input changed')
        probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)], text=True, encoding='utf-8'))
        picture = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        sound = next(s for s in probe['streams'] if s['codec_type'] == 'audio')
        seconds = float(picture['duration'])
        assert (picture['width'], picture['height'], picture['codec_name'], sound['codec_name']) == (1080, 1920, 'h264', 'aac')
        assert picture['avg_frame_rate'] == '24/1' and picture['pix_fmt'] == 'yuv420p'
        assert int(sound['sample_rate']) == 48000 and sound['channels'] == 2
        assert abs(seconds - sum(row['dur'] for row in rows)) < 0.05
        assert abs(seconds - float(sound['duration'])) < 0.06
        assert has_faststart(video)
        old_receipt = out / 'render_receipt.json'
        prior = json.loads(old_receipt.read_text('utf-8')) if old_receipt.exists() else {}
        if prior.get('video_sha256') == video_hash and prior.get('full_decode_pass') is True:
            peak_db = prior['decoded_peak_db']
            decode_reused = True
        else:
            checked = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-v', 'info', '-xerror', '-i', str(video), '-map', '0:v:0', '-map', '0:a:0', '-af', 'astats=metadata=1:reset=0', '-f', 'null', os.devnull], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
            (out / 'decode-check.txt').write_text(checked.stderr, encoding='utf-8')
            assert checked.returncode == 0, f'Full decode failed: {film["key"]}'
            peaks = [float(x) for x in re.findall(r'Peak level dB:\s*(-?[\d.]+)', checked.stderr)]
            assert peaks, f'Missing decoded audio peak: {film["key"]}'
            peak_db = max(peaks)
            assert peak_db < -0.01, (film['key'], 'encoded audio clips', peak_db)
            decode_reused = False
        subtitle_info = captions(out, film, rows)
        receipt = {
            'schema': SCHEMA, 'film': film['key'], 'title': film['title'],
            'manifest_film_sha256': film_digest(film), 'english_source_sha256': film['source_sha256'],
            'video_sha256': video_hash, 'bytes': video.stat().st_size, 'seconds': seconds,
            'scenes': len(rows), 'width': 1080, 'height': 1920, 'fps': 24, 'video_codec': 'h264',
            'audio_codec': 'aac', 'audio_hz': 48000, 'channels': 2,
            'full_decode_pass': True, 'decoded_peak_db': peak_db, 'faststart': True,
            'synthetic_narration': True, 'voice': 'ef_dora', 'language': 'es', 'no_spend': True,
            'source_dependency_hashes': SOURCE_HASHES, **subtitle_info,
        }
        write_json(out / 'render_receipt.json', receipt)
        print(json.dumps({'phase': 'verify', 'film': film['key'], 'seconds': seconds, 'bytes': video.stat().st_size, 'sha256': video_hash, 'decode_reused': decode_reused}, ensure_ascii=False), flush=True)


def dispatch(args, root: Path, films: list[dict], runtime: Path) -> None:
    assert runtime.is_file(), f'Installed runtime missing: {runtime}'
    command = [str(runtime), '-B', str(Path(__file__).resolve()), '--root', str(root),
               '--manifest', str(args.manifest.resolve()), '--phase', args.phase,
               '--films', ','.join(f['key'] for f in films), '--worker']
    subprocess.run(command, check=True, cwd=str(root))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--phase', required=True, choices=['check', 'voice', 'graphics', 'preview', 'render', 'verify', 'all'])
    parser.add_argument('--films', help='Comma-separated film keys; default all nine.')
    parser.add_argument('--time-budget', type=float, default=0, help='Voice-phase soft budget in seconds; stops between complete WAVs and resumes from cache. Use 180 for a 300-second foreground command.')
    parser.add_argument('--graphics-python', type=Path, default=DEFAULT_GRAPHICS_PYTHON)
    parser.add_argument('--qt-python', type=Path, default=DEFAULT_QT_PYTHON)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    assert args.time_budget >= 0, '--time-budget must be nonnegative'
    root = (args.root or infer_root()).resolve()
    args.manifest = args.manifest.resolve()
    manifest = json.loads(args.manifest.read_text('utf-8-sig'))
    assert_sources(root, manifest)
    selected = args.films.split(',') if args.films else list(EXPECTED_COUNTS)
    assert selected and len(set(selected)) == len(selected) and set(selected) <= set(EXPECTED_COUNTS)
    lookup = {film['key']: film for film in manifest['films']}
    films = [lookup[key] for key in selected]
    os.chdir(root)
    phases = ['voice', 'graphics', 'preview', 'render', 'verify'] if args.phase == 'all' else [args.phase]
    for phase in phases:
        args.phase = phase
        if phase == 'check':
            print(json.dumps({'phase': 'check', 'films': len(manifest['films']), 'scenes': sum(len(f['scenes']) for f in manifest['films']), 'production_sources_match': True}), flush=True)
        elif phase == 'voice':
            result = voice_phase(root, manifest, films, time_budget=args.time_budget)
            if result.get('pending'):
                return
        elif phase == 'graphics':
            if args.worker:
                graphics_phase(root, films)
            else:
                dispatch(args, root, films, args.graphics_python)
        elif phase in {'preview', 'render'}:
            if args.worker:
                qt_phase(root, films, phase)
            else:
                dispatch(args, root, films, args.qt_python)
        elif phase == 'verify':
            verify_phase(root, films)


if __name__ == '__main__':
    main()
