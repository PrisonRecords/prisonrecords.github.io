"""Foreground-only fallback for encoding long Spanish editions in bounded chunks.

Plan contiguous groups of complete scenes, encode video-only parts, then mux one
continuous AAC track from the existing mix.wav. Never edits the approved runner
or an English edition. The ordinary runner's verify phase validates the result.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import wave

sys.dont_write_bytecode = True
OWNER = 'one-more-day-spanish-chunks/1'
FPS = 24
TIMESCALE = 12288


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load_runner(path: Path, expected: str):
    assert re.fullmatch(r'[a-f0-9]{64}', expected), 'Pass the approved runner SHA-256.'
    assert sha256(path) == expected, 'Approved runner hash does not match.'
    spec = importlib.util.spec_from_file_location('_approved_spanish_runner', path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_inputs(args, runner):
    manifest = json.loads(args.manifest.read_text('utf-8-sig'))
    runner.assert_sources(args.root, manifest)
    film = next(f for f in manifest['films'] if f['key'] == args.film)
    out, rows = runner.read_timed(args.root, film)
    graphics = json.loads((out / 'graphics-receipt.json').read_text('utf-8'))
    assert graphics['manifest_film_sha256'] == runner.film_digest(film)
    for filename, field in [('timed.json', 'timed_json_sha256'), ('mix.wav', 'mix_sha256'), ('seq.json', 'seq_sha256')]:
        assert sha256(out / filename) == graphics[field], (filename, 'graphics input changed')
    seq = json.loads((out / 'seq.json').read_text('utf-8'))
    assert len(seq) == len(rows)
    for scene, row in zip(seq, rows):
        assert abs(scene['dur'] - row['dur']) < 1e-8
        assert abs(round(scene['dur'] * FPS) - scene['dur'] * FPS) < 1e-8
    total_frames = sum(round(r['dur'] * FPS) for r in rows)
    with contextlib.closing(wave.open(str(out / 'mix.wav'), 'rb')) as audio:
        assert audio.getframerate() == 48000 and audio.getnchannels() == 2
        assert audio.getnframes() == total_frames * (48000 // FPS)
    keys = sorted({s['bg'] for s in seq} | {layer[0] for s in seq for layer in s['layers']})
    assert all(re.fullmatch(r'[A-Za-z0-9_-]+', key) for key in keys)
    assets = {key + '.png': sha256(out / (key + '.png')) for key in keys}
    fingerprints = {
        'manifest_film_sha256': runner.film_digest(film),
        'english_source_sha256': film['source_sha256'],
        'timed_json_sha256': sha256(out / 'timed.json'),
        'seq_sha256': sha256(out / 'seq.json'),
        'mix_sha256': sha256(out / 'mix.wav'),
        'colors_sha256': sha256(out / 'colors.json'),
        'runner_sha256': args.runner_sha256,
        'chunk_runner_sha256': sha256(Path(__file__).resolve()),
        'assets': assets,
    }
    return manifest, film, out, rows, seq, total_frames, fingerprints


def encoder_settings(runner, film: dict) -> dict:
    if film['key'] == 'feature':
        crf, video_rate, audio_rate = '23', '620k', '128k'
    elif film['key'] in runner.SHORT_KEYS:
        crf, video_rate, audio_rate = '21', '1600k', '160k'
    else:
        crf, video_rate, audio_rate = '23', '1000k', '144k'
    return {'crf': crf, 'video_maxrate': video_rate, 'audio_bitrate': audio_rate,
            'fps': FPS, 'width': 1080, 'height': 1920, 'gop': 72,
            'b_frames': 0, 'timescale': TIMESCALE, 'preset': 'veryfast'}


def parts_root(out: Path, runner) -> Path:
    folder = out / 'encode-parts'
    marker = folder / 'owner.json'
    if folder.exists():
        if marker.exists():
            assert json.loads(marker.read_text('utf-8')) == {'owner': OWNER}
        else:
            assert not any(folder.iterdir()), 'Refusing an unowned nonempty parts directory.'
    else:
        folder.mkdir()
    runner.write_json(marker, {'owner': OWNER})
    return folder


def group_scenes(rows: list[dict], maximum: float) -> list[dict]:
    assert 0 < maximum <= 90, '--max-seconds must be greater than zero and at most 90.'
    maximum_frames = math.floor(maximum * FPS)
    groups, first, first_frame, frames = [], 0, 0, 0
    for i, row in enumerate(rows):
        count = round(row['dur'] * FPS)
        assert count <= maximum_frames, f'Scene {i + 1} is longer than --max-seconds; increase the limit while keeping it <=90.'
        if frames and frames + count > maximum_frames:
            groups.append({'index': len(groups) + 1, 'start_scene': first, 'end_scene_exclusive': i,
                           'start_frame': first_frame, 'frame_count': frames, 'seconds': frames / FPS})
            first, first_frame, frames = i, first_frame + frames, 0
        frames += count
    if frames:
        groups.append({'index': len(groups) + 1, 'start_scene': first, 'end_scene_exclusive': len(rows),
                       'start_frame': first_frame, 'frame_count': frames, 'seconds': frames / FPS})
    assert [n for group in groups for n in range(group['start_scene'], group['end_scene_exclusive'])] == list(range(len(rows)))
    assert all(group['seconds'] <= maximum for group in groups)
    return groups


def create_plan(args, runner, inputs):
    _, film, out, rows, _, total_frames, fingerprints = inputs
    payload = {
        'owner': OWNER, 'film': film['key'], 'fps': FPS,
        'max_seconds': args.max_seconds, 'total_frames': total_frames,
        'seconds': total_frames / FPS, 'inputs': fingerprints,
        'encoder': encoder_settings(runner, film),
        'chunks': group_scenes(rows, args.max_seconds),
    }
    identity = hashlib.sha256(runner.json_bytes(payload)).hexdigest()
    plan = {**payload, 'plan_sha256': identity}
    parts = parts_root(out, runner)
    folder = parts / ('plan-' + identity[:16])
    folder.mkdir(exist_ok=True)
    target = folder / 'plan.json'
    if target.exists():
        assert json.loads(target.read_text('utf-8')) == plan
    else:
        assert not any(folder.iterdir()), 'Refusing an unowned plan directory.'
        runner.write_json(target, plan)
    runner.write_json(parts / 'active-plan.json', {'plan_sha256': identity})
    print(json.dumps({'phase': 'plan', 'film': film['key'], 'plan_sha256': identity,
                      'chunks': plan['chunks'], 'seconds': plan['seconds']}, ensure_ascii=False), flush=True)


def read_plan(args, runner, inputs):
    _, film, out, _, _, _, fingerprints = inputs
    parts = out / 'encode-parts'
    assert json.loads((parts / 'owner.json').read_text('utf-8')) == {'owner': OWNER}
    identity = args.plan_id or json.loads((parts / 'active-plan.json').read_text('utf-8'))['plan_sha256']
    assert re.fullmatch(r'[a-f0-9]{64}', identity)
    folder = parts / ('plan-' + identity[:16])
    plan = json.loads((folder / 'plan.json').read_text('utf-8'))
    payload = {k: v for k, v in plan.items() if k != 'plan_sha256'}
    assert hashlib.sha256(runner.json_bytes(payload)).hexdigest() == identity == plan['plan_sha256']
    assert plan['owner'] == OWNER and plan['film'] == film['key']
    assert plan['inputs'] == fingerprints, 'Inputs changed. Create a new plan; prior parts stay preserved.'
    assert plan['encoder'] == encoder_settings(runner, film)
    return plan, folder


def probe_video(path: Path) -> dict:
    data = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-show_data_hash', 'sha256', '-of', 'json', str(path)],
        text=True, encoding='utf-8', timeout=25))
    video = next(s for s in data['streams'] if s['codec_type'] == 'video')
    assert (video['codec_name'], video['width'], video['height'], video['pix_fmt'], video['avg_frame_rate']) == ('h264', 1080, 1920, 'yuv420p', '24/1')
    assert video['time_base'] == f'1/{TIMESCALE}' and video['has_b_frames'] == 0
    assert video.get('extradata_hash'), 'ffprobe did not return codec extradata hash.'
    return {'data': data, 'video': video,
            'signature': {key: video.get(key) for key in ('codec_name', 'codec_tag_string', 'profile', 'level', 'width', 'height', 'pix_fmt', 'avg_frame_rate', 'r_frame_rate', 'time_base', 'has_b_frames', 'sample_aspect_ratio', 'color_range', 'color_space', 'color_transfer', 'color_primaries', 'extradata_hash')}}


def assert_part(path: Path, chunk: dict) -> dict:
    result = probe_video(path)
    video, data = result['video'], result['data']
    assert len(data['streams']) == 1, 'Each part must be video-only.'
    assert int(video['nb_frames']) == chunk['frame_count']
    assert abs(float(video['duration']) - chunk['seconds']) < 0.0001
    assert abs(float(video.get('start_time', 0))) < 0.0001
    packet = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-read_intervals', '%+#1',
        '-show_packets', '-show_entries', 'packet=pts_time,dts_time,flags', '-of', 'json', str(path)
    ], text=True, encoding='utf-8', timeout=25))['packets'][0]
    assert 'K' in packet['flags'], 'Part must begin with an independent keyframe.'
    assert abs(float(packet['pts_time'])) < 0.0001 and abs(float(packet['dts_time'])) < 0.0001
    return result['signature']


def frame_environment(args, runner, out: Path) -> dict:
    code = (args.root / 'video/shorts/render.py').read_text('utf-8')
    sentinel = "if '--preview' in sys.argv:"
    assert code.count(sentinel) == 1
    code = code.split(sentinel)[0]
    for before, after in [
        ("Path('video/shorts')", "Path('video/explain')"),
        ('if i<5 else', 'if i<len(seq)-1 else'),
        ('*794/30', '*794/sum(x["dur"] for x in seq)'),
    ]:
        code = runner.replace_once(code, before, after)
    env = {'__file__': str(args.root / 'video/explain/render.py'), '__name__': '__spanish_chunk_frame__'}
    argv = sys.argv
    try:
        sys.argv = [str(args.root / 'video/explain/render.py'), out.name]
        exec(compile(code, str(args.root / 'video/explain/render.py'), 'exec'), env)
    finally:
        sys.argv = argv
    return env


def encode_chunk(args, runner, inputs, plan, folder):
    _, film, out, rows, _, _, _ = inputs
    assert args.chunk is not None and 1 <= args.chunk <= len(plan['chunks']), '--chunk is a one-based plan index.'
    chunk = plan['chunks'][args.chunk - 1]
    stem = f'chunk-{args.chunk:04d}'
    target, receipt_path = folder / (stem + '.mp4'), folder / (stem + '.json')
    if target.exists() and receipt_path.exists():
        prior = json.loads(receipt_path.read_text('utf-8'))
        if prior.get('plan_sha256') == plan['plan_sha256'] and prior.get('video_sha256') == sha256(target):
            assert prior['chunk'] == chunk
            print(json.dumps({'phase': 'chunk', 'film': film['key'], 'chunk': args.chunk, 'reused': True, 'seconds': chunk['seconds']}), flush=True)
            return
    started = time.monotonic()
    frame_env = frame_environment(args, runner, out)
    cfg = plan['encoder']
    temporary = folder / (stem + '.incomplete.mp4')
    command = [
        'ffmpeg', '-hide_banner', '-nostats', '-v', 'error', '-y',
        '-f', 'rawvideo', '-s', '1080x1920', '-r', str(FPS), '-pix_fmt', 'bgra', '-i', 'pipe:0',
        '-an', '-vf', 'scale=out_color_matrix=bt709,format=yuv420p',
        '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
        '-c:v', 'libx264', '-preset', cfg['preset'], '-crf', cfg['crf'],
        '-maxrate', cfg['video_maxrate'], '-bufsize', '3500k',
        '-g', str(cfg['gop']), '-keyint_min', str(cfg['gop']), '-sc_threshold', '0',
        '-bf', '0', '-x264-params', 'open-gop=0',
        '-frames:v', str(chunk['frame_count']), '-video_track_timescale', str(TIMESCALE),
        '-movflags', '+faststart', '-map_metadata', '-1',
        '-fflags', '+bitexact', '-flags:v', '+bitexact+cgop', str(temporary),
    ]
    count = 0
    process = None
    with (folder / (stem + '.ffmpeg.log')).open('wb') as log:
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
            assert process.stdin is not None
            for i in range(chunk['start_scene'], chunk['end_scene_exclusive']):
                for n in range(round(rows[i]['dur'] * FPS)):
                    if count % FPS == 0:
                        assert time.monotonic() - started < args.time_budget, 'Chunk reached its foreground budget. Re-plan with smaller --max-seconds.'
                    frame = frame_env['frame'](i, n / FPS)
                    assert (frame.width(), frame.height()) == (1080, 1920)
                    process.stdin.write(frame.constBits())
                    count += 1
            process.stdin.close()
            assert count == chunk['frame_count']
            remaining = max(1, args.time_budget - (time.monotonic() - started))
            assert process.wait(timeout=remaining) == 0, 'Chunk encoder failed; inspect its ffmpeg log.'
        finally:
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    signature = assert_part(temporary, chunk)
    assert load_inputs(args, runner)[-1] == plan['inputs'], 'Inputs changed while rendering.'
    temporary.replace(target)
    runner.write_json(receipt_path, {
        'owner': OWNER, 'plan_sha256': plan['plan_sha256'], 'chunk': chunk,
        'video_sha256': sha256(target), 'bytes': target.stat().st_size,
        'codec_signature': signature, 'elapsed_seconds': round(time.monotonic() - started, 3),
    })
    print(json.dumps({'phase': 'chunk', 'film': film['key'], 'chunk': args.chunk,
                      'seconds': chunk['seconds'], 'frames': count, 'elapsed_seconds': round(time.monotonic() - started, 3), 'reused': False}), flush=True)


def finalize(args, runner, inputs, plan, folder):
    _, film, out, _, _, total_frames, _ = inputs
    target = out / 'short.mp4'
    encoded_path = out / 'encode-receipt.json'
    if target.exists() and encoded_path.exists():
        previous = json.loads(encoded_path.read_text('utf-8'))
        if previous.get('chunk_plan_sha256') == plan['plan_sha256'] and previous.get('video_sha256') == sha256(target):
            print(json.dumps({'phase': 'finalize', 'film': film['key'], 'reused': True, 'seconds': plan['seconds']}), flush=True)
            return
    started = time.monotonic()
    paths, signature = [], None
    for chunk in plan['chunks']:
        assert time.monotonic() - started < args.time_budget
        stem = f'chunk-{chunk["index"]:04d}'
        path = folder / (stem + '.mp4')
        receipt = json.loads((folder / (stem + '.json')).read_text('utf-8'))
        assert receipt['owner'] == OWNER and receipt['plan_sha256'] == plan['plan_sha256']
        assert receipt['chunk'] == chunk and receipt['video_sha256'] == sha256(path)
        current = assert_part(path, chunk)
        assert current == receipt['codec_signature']
        if signature is None:
            signature = current
        assert current == signature, 'Parts have incompatible codec parameters; do not concatenate.'
        paths.append(path)
    assert sum(c['frame_count'] for c in plan['chunks']) == total_frames
    concat = folder / 'concat.txt'
    concat.write_text(''.join("file '" + path.name + "'\n" for path in paths), encoding='ascii')
    cfg = plan['encoder']
    temporary = out / 'short.chunked.incomplete.mp4'
    command = [
        'ffmpeg', '-hide_banner', '-nostats', '-v', 'error', '-y',
        '-f', 'concat', '-safe', '1', '-i', str(concat), '-i', str(out / 'mix.wav'),
        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
        '-af', 'volume=-1dB', '-c:a', 'aac', '-b:a', cfg['audio_bitrate'],
        '-t', f'{plan["seconds"]:.6f}', '-video_track_timescale', str(TIMESCALE),
        '-movflags', '+faststart', '-map_metadata', '-1',
        '-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact', str(temporary),
    ]
    remaining = max(1, args.time_budget - (time.monotonic() - started))
    with (folder / 'finalize.ffmpeg.log').open('wb') as log:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=log, timeout=remaining)
    result = probe_video(temporary)
    video = result['video']
    audio = next(s for s in result['data']['streams'] if s['codec_type'] == 'audio')
    assert len(result['data']['streams']) == 2
    assert result['signature'] == signature
    assert int(video['nb_frames']) == total_frames
    assert abs(float(video['duration']) - plan['seconds']) < 0.0001
    assert audio['codec_name'] == 'aac' and int(audio['sample_rate']) == 48000 and audio['channels'] == 2
    assert abs(float(video['duration']) - float(audio['duration'])) < 0.06
    assert runner.has_faststart(temporary)
    assert load_inputs(args, runner)[-1] == plan['inputs'], 'Inputs changed during finalization.'
    temporary.replace(target)
    runner.write_json(encoded_path, {
        'manifest_film_sha256': runner.film_digest(film),
        'timed_json_sha256': sha256(out / 'timed.json'),
        'seq_sha256': sha256(out / 'seq.json'), 'mix_sha256': sha256(out / 'mix.wav'),
        'video_sha256': sha256(target), 'fps': FPS,
        'video_maxrate': cfg['video_maxrate'], 'audio_bitrate': cfg['audio_bitrate'],
        'chunk_plan_sha256': plan['plan_sha256'], 'chunk_count': len(plan['chunks']),
        'continuous_audio_encode': True, 'video_concat_stream_copy': True,
    })
    print(json.dumps({'phase': 'finalize', 'film': film['key'], 'seconds': plan['seconds'],
                      'frames': total_frames, 'bytes': target.stat().st_size, 'sha256': sha256(target),
                      'next': 'Run the approved render_spanish.py --phase verify for this film.', 'reused': False}), flush=True)


def dispatch_qt(args):
    runtime = args.qt_python
    assert runtime and runtime.is_file(), 'Pass --qt-python with the installed PySide6 runtime for chunk encoding.'
    command = [str(runtime), '-B', str(Path(__file__).resolve()), '--root', str(args.root),
               '--manifest', str(args.manifest), '--runner', str(args.runner),
               '--runner-sha256', args.runner_sha256, '--phase', 'chunk', '--film', args.film,
               '--chunk', str(args.chunk), '--time-budget', str(args.time_budget), '--worker']
    if args.plan_id:
        command += ['--plan-id', args.plan_id]
    subprocess.run(command, check=True, cwd=str(args.root), timeout=args.time_budget + 45)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--runner', type=Path, default=Path(__file__).resolve().with_name('render_spanish.py'))
    parser.add_argument('--runner-sha256', required=True)
    parser.add_argument('--phase', choices=['plan', 'chunk', 'finalize'], required=True)
    parser.add_argument('--film', required=True)
    parser.add_argument('--max-seconds', type=float, default=45, help='Complete scenes per group; <=90, default45.')
    parser.add_argument('--chunk', type=int, help='One-based chunk number returned by plan.')
    parser.add_argument('--plan-id', help='Exact plan SHA-256; defaults to this film\'s active plan.')
    parser.add_argument('--time-budget', type=float, default=240, help='Foreground work budget; default240, maximum240.')
    parser.add_argument('--qt-python', type=Path, help='Existing Python with PySide6; required for chunk phase unless already in worker.')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    assert 0 < args.time_budget <= 240, 'Keep foreground budget at most240 seconds.'
    args.root, args.manifest, args.runner = args.root.resolve(), args.manifest.resolve(), args.runner.resolve()
    os.chdir(args.root)
    runner = load_runner(args.runner, args.runner_sha256)
    assert args.film in runner.EXPECTED_COUNTS
    if args.phase == 'chunk' and not args.worker:
        dispatch_qt(args)
        return
    inputs = load_inputs(args, runner)
    if args.phase == 'plan':
        create_plan(args, runner, inputs)
    else:
        plan, folder = read_plan(args, runner, inputs)
        if args.phase == 'chunk':
            encode_chunk(args, runner, inputs, plan, folder)
        else:
            finalize(args, runner, inputs, plan, folder)


if __name__ == '__main__':
    main()
