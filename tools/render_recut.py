"""Isolated bilingual recut adapter for the installed One More Day toolchain.

Read-only validation: --phase check. Media phases require a frozen manifest and
its exact --manifest-sha256. No installation, network, publication, or edits to
the original renderers. Pass installed Python runtimes explicitly or by the
ONE_MORE_DAY_GRAPHICS_PYTHON / ONE_MORE_DAY_QT_PYTHON environment variables.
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
import subprocess
import sys
import textwrap
import time
import types
import wave

sys.dont_write_bytecode = True
SCHEMA = 'one-more-day-recut/1'
RUNNER_SHA = '7dc964d36c1ee5818fd38d1c42fbea93f298fdf8ac5f2df6efeadce1d8bb8052'
CHUNKS_SHA = '974f9c2bec49909815b3d66fbeabe7cad7aa24fe50438e9e280bbf0f47cde342'
VOICES = {
    'en': {'name': 'af_heart', 'language': 'en-us', 'speed': 1.03},
    'es': {'name': 'ef_dora', 'language': 'es', 'speed': 1.03},
}
ICONS = set('state doc check law people chair money store time scales bed phone repair unknown corporate vault prison'.split())


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')


def replace_exact(text, old, new, count=1):
    assert text.count(old) == count, ('Dependency source changed', old)
    return text.replace(old, new)


def vote_layout(names, measure, *, width=795, height=420, minimum=38, maximum=46, gap=32):
    """Fit one/two columns, wrapping full names without squeezing or omissions."""
    assert names and all(isinstance(name, str) and name.strip() for name in names)
    for size in range(maximum, minimum - 1, -1):
        for columns in (1, 2):
            row_height = math.ceil(size * 1.25)
            cell_width = (width - (columns - 1) * gap) / columns
            wrapped = []
            for name in names:
                lines, line = [], ''
                for word in name.split():
                    candidate = (line + ' ' + word).strip()
                    if line and measure(candidate, size) > cell_width:
                        lines.append(line)
                        line = word
                    else:
                        line = candidate
                lines.append(line)
                wrapped.append(lines)
            if any(len(lines) > 2 or any(measure(line, size) > cell_width for line in lines) for lines in wrapped):
                continue
            splits = [len(names)] if columns == 1 else sorted(range(1, len(names)), key=lambda n: abs(n - math.ceil(len(names) / 2)))
            for split in splits:
                groups = [wrapped] if columns == 1 else [wrapped[:split], wrapped[split:]]
                if max(sum(len(lines) for lines in group) * row_height for group in groups) > height:
                    continue
                items = []
                for column, group in enumerate(groups):
                    offset = 0
                    for lines in group:
                        items.append({'column': column, 'offset': offset, 'lines': lines})
                        offset += len(lines) * row_height
                return {'columns': columns, 'rows': max(map(len, groups)), 'size': size, 'row_height': row_height, 'cell_width': cell_width, 'gap': gap, 'items': items}
    raise AssertionError('Roll-call names do not fit at a readable size. Split the list across more scenes or use shorter exact display names.')


def load_manifest(args):
    raw_hash = sha(args.manifest)
    if args.manifest_sha256:
        assert raw_hash == args.manifest_sha256, 'Manifest changed after approval.'
    value = json.loads(args.manifest.read_text('utf-8-sig'))
    assert value.get('schema') == SCHEMA
    assert re.fullmatch(r'main-recut-[a-z0-9-]+', value['release_id'])
    if args.phase != 'check':
        assert value.get('frozen') is True and args.manifest_sha256, 'Freeze the script and pass its exact SHA-256 before generating media.'
    sources = value['sources']
    assert isinstance(sources, dict) and sources
    for key, source in sources.items():
        assert re.fullmatch(r'[A-Za-z0-9_-]+', key)
        assert isinstance(source, dict) and source.get('url', '').startswith('https://')
        assert source.get('title') and not any(ch.isspace() for ch in source['url'])
    keys = [film['key'] for film in value['films']]
    assert keys and len(keys) == len(set(keys))
    for film in value['films']:
        assert re.fullmatch(r'[a-z][a-z0-9-]{0,31}', film['key'])
        assert film['language'] in VOICES and film.get('title')
        film['voice'] = VOICES[film['language']]
        scenes = film['scenes']
        assert scenes and len({row['id'] for row in scenes}) == len(scenes)
        source_map = []
        for index, row in enumerate(scenes):
            assert all(isinstance(row.get(k), str) and row[k].strip() for k in ('id', 'head', 'body', 'cite'))
            assert all(k not in row for k in ('wav', 'start', 'dur'))
            ids = row['source_id']
            if isinstance(ids, str):
                ids = [ids]
            assert ids and len(ids) == len(set(ids)) and set(ids) <= set(sources)
            row['source_id'] = ids
            row['index'] = index
            row['sources'] = [sources[key]['url'] for key in ids]
            row['url'] = row['sources'][0]
            nodes, edges = row.get('nodes', []), row.get('edges', [])
            assert len(nodes) <= 3 and len(edges) == max(0, len(nodes) - 1)
            for node in nodes:
                assert node['icon'] in ICONS and node.get('label')
            for edge in edges:
                assert edge.get('label') and edge.get('status') in {'documented', 'authorized', 'proposed', 'unresolved'}
            if 'vote_names' in row:
                names = row['vote_names']
                assert isinstance(names, list) and names and len(names) == len(set(names))
                assert all(isinstance(name, str) and name.strip() for name in names)
                assert isinstance(row.get('vote_heading'), str) and row['vote_heading'].strip()
                assert not nodes and not edges, 'A roll-call list replaces the scene diagram.'
                assert isinstance(row.get('vote_tally', row['body']), str)
            source_map.append({'scene': row['id'], 'sources': {key: sources[key] for key in ids}})
        film['source_map_sha256'] = hashlib.sha256(canonical(source_map)).hexdigest()
    return value


def load_components(args, manifest):
    assert sha(args.runner) == RUNNER_SHA, 'Approved offline runner changed.'
    code = args.runner.read_text('utf-8')
    # Keep the proven timing, audio, Qt encoder, and complete-decode checks.
    # Names below are changed only in memory; the source file stays untouched.
    code = code.replace('english_source_sha256', 'source_map_sha256')
    code = code.replace("film['source_sha256']", "film['source_map_sha256']")
    code = code.replace('spanish-owner.json', 'recut-owner.json')
    code = replace_exact(code, "'normalization': 'es/1'", "'normalization': cfg['language'] + '/recut1'")
    code = replace_exact(code, "'voice': 'ef_dora', 'language': 'es'", "'voice': film['voice']['name'], 'language': film['language']")
    runner = types.ModuleType('_recut_components')
    runner.__file__ = str(args.runner)
    exec(compile(code, str(args.runner), 'exec'), runner.__dict__)
    runner.SCHEMA = SCHEMA
    runner.OWNER = 'one-more-day-recut-renderer/1'
    runner.EXPECTED_COUNTS = {film['key']: len(film['scenes']) for film in manifest['films']}
    runner.output_path = lambda root, film: root / 'video/explain' / (manifest['release_id'] + '-' + film['key'])
    runner.captions = lambda out, film, rows: write_captions(runner, out, film, rows)

    def assert_sources(root, current):
        assert current['release_id'] == manifest['release_id']
        for relative, expected in runner.SOURCE_HASHES.items():
            assert sha(root / relative) == expected, ('Original dependency changed', relative)
        assert sha(args.runner) == RUNNER_SHA and sha(args.chunks) == CHUNKS_SHA
        if args.manifest_sha256:
            assert sha(args.manifest) == args.manifest_sha256

    runner.assert_sources = assert_sources
    runner.assert_sources(args.root, manifest)
    return runner


def english_speech(text):
    from num2words import num2words
    text = text.replace('~', ' ').replace('U.S.', 'United States')
    for old, new in [('GEO', 'Geo'), ('LaSalle', 'La Salle'), ('CoreCivic', 'Core Civic'), ('MTC', 'M T C'), ('CCA', 'C C A'), ('BOP', 'B O P'), ('LLC', 'L L C')]:
        text = text.replace(old, new)
    text = re.sub(r'\bFY\s*(\d{4})\b', lambda m: 'fiscal year ' + num2words(int(m[1]), to='year', lang='en'), text)
    text = re.sub(r'\$([\d,]+(?:\.\d+)?)(?:[ \t]+(billion|million|thousand)\b)?', lambda m: num2words(float(m[1].replace(',', '')), lang='en') + (' ' + m[2] if m[2] else '') + ' dollars', text)
    text = re.sub(r'(?<=\d)[–—](?=\d)', ' through ', text)
    return text


def voice_phase(args, runner, manifest, films):
    started = time.monotonic()
    spanish = runner.normalize_spanish
    for film in films:
        remaining = max(0.01, args.time_budget - (time.monotonic() - started))
        runner.normalize_spanish = spanish if film['language'] == 'es' else english_speech
        result = runner.voice_phase(args.root, {'voice': film['voice']}, [film], time_budget=remaining)
        if result.get('pending'):
            return


def graphic_environment(args, runner):
    explain = args.root / 'video/explain'
    sys.path.insert(0, str(explain))
    base = (args.root / 'video/shorts/base.py').read_text('utf-8')
    base = replace_exact(base, "B=json.loads(Path('Working map.json').read_bytes())", "B={'cards': []}")
    base = replace_exact(base, "people={s:next(c for c in B['cards']if c.get('profile')==n and c.get('party') and c.get('portrait'))for s,n in states.items()}", 'people={}')
    code = (explain / 'build.py').read_text('utf-8')
    assert code.count('for name in sys.argv[1:]:') == 1
    code = code.split('for name in sys.argv[1:]:')[0]
    code = replace_exact(code, "exec(Path('video/shorts/base.py').read_text('utf8'))", 'exec(RECUT_BASE_SOURCE)')
    code = replace_exact(code, "order={'ethics':['GA','LA'],'money':['FL','TX'],'history':['TN','GA']}[name]", "order=['TX','TN','GA','LA','FL']")
    env = {'__file__': str(explain / 'build.py'), '__name__': '_recut_graphics', 'RECUT_BASE_SOURCE': base}
    exec(compile(code, str(explain / 'build.py'), 'exec'), env)
    env['texture'] = lambda image, grain=0: image
    return env


def graphics_phase(args, runner, films):
    import numpy as np
    from scipy.io import wavfile

    for film in films:
        out, rows = runner.read_timed(args.root, film)
        env = graphic_environment(args, runner)
        env.update(P=out, seq=[], layers=[], yellow='#ffda4e', blue='#163c73')
        env['drawbg'](env['ink'], 'dark')
        env['drawbg'](env['blue'], 'blue')
        runner.write_json(out / 'colors.json', [env['yellow'], env['blue']])
        put, label = env['put'], env['label']
        chalk, accent = env['chalk'], env['yellow']
        vote_displays = []

        def lines(text, x, y, width, size, minimum, height, *, color=chalk, at=0.1, font='segoeuib', center=False):
            if not text:
                return
            text = str(text).replace('~', ' ')
            while size >= minimum:
                wrapped = [line for paragraph in text.splitlines() for line in env['wrap'](paragraph, width, size, font)]
                if len(wrapped) * size * 1.18 <= height:
                    break
                size -= 1
            assert size >= minimum, ('Too much visible text; shorten this field', film['key'], text)
            for n, line in enumerate(wrapped):
                tile = label(line, size, color, width, font)
                put(tile, x - tile.width // 2 if center else x, y + round(n * size * 1.18), at + n * .08, 'up')

        for index, row in enumerate(rows):
            spanish = film['language'] == 'es'
            series = 'UN DÍA MÁS · ESPAÑOL' if spanish else 'ONE MORE DAY · ENGLISH'
            env['start'](row['dur'], series, f'{index + 1:02} / {len(rows):02}', index % 4 == 0 or index == len(rows) - 1)
            lines(row.get('date', ''), 76, 285, 795, 44, 40, 58, color=accent)
            lines(row['head'].upper(), 76, 365, 795, 98, 76, 205, color=accent, font='impact')
            identity = ' · '.join(str(row.get(k, '')).strip() for k in ('politician', 'party') if row.get(k))
            lines(identity, 76, 583, 795, 46, 42, 104)
            lines(row.get('action', ''), 76, 700, 795, 45, 40, 107, color=accent)
            nodes, edges = row.get('nodes', []), row.get('edges', [])
            if row.get('vote_names'):
                fonts = {}

                def measure_name(name, size):
                    if size not in fonts:
                        fonts[size] = env['ImageFont'].truetype('c:/windows/fonts/segoeuib.ttf', size)
                    box = fonts[size].getbbox(name)
                    return max(fonts[size].getlength(name), box[2] - box[0])

                grid = vote_layout(row['vote_names'], measure_name)
                lines(row['vote_heading'], 76, 830, 795, 43, 39, 55, color=accent)
                assert len(grid['items']) == len(row['vote_names'])
                displayed_names = []
                for n, item in enumerate(grid['items']):
                    x = 76 + item['column'] * (grid['cell_width'] + grid['gap'])
                    name_layers = []
                    for line_index, name_line in enumerate(item['lines']):
                        y = 900 + item['offset'] + line_index * grid['row_height']
                        tile = label(name_line, grid['size'], chalk, int(grid['cell_width']), 'segoeuib')
                        assert tile.width <= grid['cell_width']
                        put(tile, round(x), y, .25 + n * .045, 'up')
                        name_layers.append(env['layers'][-1][0])
                    displayed_names.append({'name': row['vote_names'][n], 'layers': name_layers})
                vote_displays.append({'scene_id': row['id'], 'name_count': len(displayed_names), 'font_size': grid['size'], 'columns': grid['columns'], 'names': displayed_names})
                lines(row.get('vote_tally') or row['body'], 76, 1330, 795, 43, 37, 57, color=accent)
            centers = {1: [474], 2: [270, 678], 3: [198, 474, 750]}.get(len(nodes), [])
            for n, (node, center) in enumerate(zip(nodes, centers)):
                delay = .3 + n * .75
                tile = env['icon'](node['icon'], accent).resize((132, 132), env['Image'].Resampling.LANCZOS)
                put(tile, center - 66, 886, delay, 'pop')
                lines(node['label'], center, 1035, 230 if len(nodes) == 3 else 340, 39, 34, 103, at=delay + .12, center=True)
            for n, edge in enumerate(edges):
                x1, x2 = centers[n] + 78, centers[n + 1] - 78
                width = round(x2 - x1)
                tile = env['Image'].new('RGBA', (width, 42))
                draw = env['ImageDraw'].Draw(tile)
                if edge['status'] == 'documented':
                    draw.line((0, 21, width - 15, 21), fill=accent, width=7)
                else:
                    for x in range(0, width - 15, 18):
                        draw.line((x, 21, min(x + 10, width - 15), 21), fill=accent, width=7)
                draw.line((width - 28, 4, width - 6, 21, width - 28, 38), fill=accent, width=7, joint='curve')
                delay = .65 + n * .75
                put(tile, x1, 932, delay, 'reveal')
                lines(edge['label'], (x1 + x2) / 2, 825, min(210, width + 40), 32, 29, 82, color=accent, at=delay, center=True)
            if not row.get('vote_names'):
                lines(row['body'], 76, 1167 if nodes else 885, 795, 51 if nodes else 67, 44 if nodes else 54, 187 if nodes else 400, at=.2)
            lines(row['cite'], 76, 1401, 795, 29, 26, 68, at=0)
            statuses = {edge['status'] for edge in edges} - {'documented'}
            if statuses:
                names = {'authorized': 'autorizado' if spanish else 'authorized', 'proposed': 'propuesto' if spanish else 'proposed', 'unresolved': 'sin comprobar' if spanish else 'unresolved'}
                legend = ('Línea discontinua: ' if spanish else 'Dashed arrow: ') + ', '.join(names[k] for k in sorted(statuses))
                lines(legend, 76, 1480, 795, 28, 26, 67, at=0)
            disclosure = 'VOZ SINTÉTICA · FUENTES EN GITHUB' if spanish else 'SYNTHETIC VOICE · SOURCES ON GITHUB'
            lines(disclosure, 76, 1560, 795, 27, 25, 35, at=0)
        runner.write_json(out / 'seq.json', env['seq'])
        env['mix'](out.name)
        rate, mixed = wavfile.read(out / 'mix.wav')
        peak = float(np.max(np.abs(mixed.astype('float64') / 32768)))
        assert rate == 48000 and mixed.ndim == 2 and mixed.shape[1] == 2 and peak < .96
        assert abs(len(mixed) / rate - sum(row['dur'] for row in rows)) < .0001
        image_keys = {scene['bg'] for scene in env['seq']} | {layer[0] for scene in env['seq'] for layer in scene['layers']}
        runner.write_json(out / 'graphics-receipt.json', {
            'manifest_film_sha256': runner.film_digest(film), 'timed_json_sha256': sha(out / 'timed.json'),
            'mix_sha256': sha(out / 'mix.wav'), 'seq_sha256': sha(out / 'seq.json'),
            'adapter_sha256': sha(Path(__file__)), 'mix_peak': peak, 'audio_hz': rate, 'channels': 2,
            'assets': {key + '.png': sha(out / (key + '.png')) for key in sorted(image_keys)},
            'vote_displays': vote_displays,
        })
        print(json.dumps({'phase': 'graphics', 'film': film['key'], 'scenes': len(rows), 'mix_peak': peak}), flush=True)


def write_captions(runner, out, film, rows):
    srt, vtt = [], ['WEBVTT', '']
    spanish = film['language'] == 'es'
    transcript = [film['title'], '', ('Narración sintética' if spanish else 'Synthetic narration') + ': Kokoro ' + film['voice']['name'] + '.', '']
    previous_end = 0
    for index, row in enumerate(rows, 1):
        with contextlib.closing(wave.open(str(out / row['wav']), 'rb')) as audio:
            seconds = audio.getnframes() / audio.getframerate()
        begin, end = row['start'] + .18, row['start'] + .18 + seconds
        assert begin >= previous_end and end <= row['start'] + row['dur'] - .01
        assert abs(seconds - row['narration_seconds']) < .0001
        previous_end = end
        words = (row.get('speak') or row['body']).replace('~', ' ').strip()
        wrapped = '\n'.join(textwrap.wrap(words, 52, break_long_words=False, break_on_hyphens=False))
        srt.extend([str(index), f'{runner.stamp(begin, ",")} --> {runner.stamp(end, ",")}', wrapped, ''])
        vtt.extend([str(index), f'{runner.stamp(begin)} --> {runner.stamp(end)}', wrapped, ''])
        transcript.extend([f'{runner.stamp(row["start"])} · {row["head"]}', words, row['cite'], *row['sources']])
        if row.get('note'):
            transcript.append(row['note'])
        transcript.append('')
    for name, content in [('captions.srt', srt), ('captions.vtt', vtt), ('Narration.txt', transcript)]:
        (out / name).write_text('\n'.join(content) + '\n', encoding='utf-8')
    return {'caption_cues': len(rows), 'last_caption_end': previous_end, 'srt_sha256': sha(out / 'captions.srt'), 'vtt_sha256': sha(out / 'captions.vtt')}


def load_chunks(args, runner):
    assert sha(args.chunks) == CHUNKS_SHA
    code = args.chunks.read_text('utf-8')
    code = code.replace('english_source_sha256', 'source_map_sha256').replace("film['source_sha256']", "film['source_map_sha256']")
    code = replace_exact(code, "manifest = json.loads(args.manifest.read_text('utf-8-sig'))", 'manifest = recut_manifest(args)')
    code = replace_exact(code, 'Run the approved render_spanish.py --phase verify for this film.', 'Run render_recut.py --phase verify for this film.')
    helper = types.ModuleType('_recut_chunks')
    helper.__file__ = str(args.chunks)
    helper.recut_manifest = load_manifest
    exec(compile(code, str(args.chunks), 'exec'), helper.__dict__)
    helper.OWNER = 'one-more-day-recut-chunks/1'
    original_inputs = helper.load_inputs

    def inputs(current_args, current_runner):
        result = original_inputs(current_args, current_runner)
        result[-1]['adapter_sha256'] = sha(Path(__file__))
        return result

    helper.load_inputs = inputs
    return helper


def dispatch(args, runtime):
    assert runtime and runtime.is_file(), 'Pass the installed runtime for this phase.'
    command = [str(runtime), '-B', str(Path(__file__).resolve()), *sys.argv[1:], '--worker']
    subprocess.run(command, check=True, cwd=args.root, timeout=max(90, args.time_budget + 35))


def assert_graphics(runner, root, films):
    for film in films:
        out, _ = runner.read_timed(root, film)
        receipt = json.loads((out / 'graphics-receipt.json').read_text('utf-8'))
        assert receipt['adapter_sha256'] == sha(Path(__file__)), 'Regenerate graphics after editing the adapter.'
        for relative, expected in receipt['assets'].items():
            assert sha(out / relative) == expected, ('Graphic changed after generation', relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--runner', type=Path, help='Existing approved render_spanish.py; defaults to its production folder.')
    parser.add_argument('--chunks', type=Path, help='Existing approved render_spanish_chunks.py.')
    parser.add_argument('--phase', required=True, choices=['check', 'voice', 'graphics', 'preview', 'render', 'chunk-plan', 'chunk', 'finalize', 'verify'])
    parser.add_argument('--films', help='Comma-separated keys, normally en or es.')
    parser.add_argument('--time-budget', type=float, default=60)
    parser.add_argument('--max-seconds', type=float, default=60, help='Maximum complete-scene duration per video-only chunk, at most 90.')
    parser.add_argument('--chunk', type=int)
    parser.add_argument('--plan-id')
    parser.add_argument('--graphics-python', type=Path, default=os.environ.get('ONE_MORE_DAY_GRAPHICS_PYTHON'))
    parser.add_argument('--qt-python', type=Path, default=os.environ.get('ONE_MORE_DAY_QT_PYTHON'))
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.root, args.manifest = args.root.resolve(), args.manifest.resolve()
    production = args.root / 'video/explain/spanish-20261202'
    args.runner = (args.runner or production / 'render_spanish.py').resolve()
    args.chunks = (args.chunks or production / 'render_spanish_chunks.py').resolve()
    args.runner_sha256 = RUNNER_SHA
    assert 0 < args.time_budget <= 90, 'Use a bounded foreground budget of at most 90 seconds.'
    if args.manifest_sha256:
        assert re.fullmatch(r'[a-f0-9]{64}', args.manifest_sha256)
    manifest = load_manifest(args)
    runner = load_components(args, manifest)
    selected = args.films.split(',') if args.films else [film['key'] for film in manifest['films']]
    lookup = {film['key']: film for film in manifest['films']}
    assert selected and len(selected) == len(set(selected)) and set(selected) <= set(lookup)
    films = [lookup[key] for key in selected]
    os.chdir(args.root)
    if args.phase == 'check':
        print(json.dumps({'phase': 'check', 'frozen': manifest.get('frozen', False), 'manifest_sha256': sha(args.manifest), 'films': [{'key': f['key'], 'scenes': len(f['scenes']), 'spoken_words': sum(len((r.get('speak') or r['body']).split()) for r in f['scenes']), 'voice': f['voice'], 'output': str(runner.output_path(args.root, f))} for f in films]}, ensure_ascii=False), flush=True)
    elif args.phase == 'voice':
        voice_phase(args, runner, manifest, films)
    elif args.phase == 'graphics':
        graphics_phase(args, runner, films) if args.worker else dispatch(args, args.graphics_python)
    elif args.phase in {'preview', 'render'}:
        assert_graphics(runner, args.root, films)
        runner.qt_phase(args.root, films, args.phase) if args.worker else dispatch(args, args.qt_python)
    elif args.phase == 'verify':
        runner.verify_phase(args.root, films)
    else:
        assert len(films) == 1, 'Select exactly one film for bounded chunk work.'
        args.film = films[0]['key']
        if args.phase == 'chunk' and not args.worker:
            dispatch(args, args.qt_python)
            return
        helper = load_chunks(args, runner)
        assert_graphics(runner, args.root, films)
        inputs = helper.load_inputs(args, runner)
        if args.phase == 'chunk-plan':
            helper.create_plan(args, runner, inputs)
        else:
            plan, folder = helper.read_plan(args, runner, inputs)
            if args.phase == 'chunk':
                helper.encode_chunk(args, runner, inputs, plan, folder)
            else:
                helper.finalize(args, runner, inputs, plan, folder)


if __name__ == '__main__':
    main()
