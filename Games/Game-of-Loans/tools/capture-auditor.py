#!/usr/bin/env python3
"""Record the real auditor encounter in the local Nora studio, with the game's audio.

Requires Python 3.9+, Playwright (pip install playwright; playwright install chromium),
and FFmpeg with libx264 and AAC on PATH.
  python tools/capture-auditor.py --build dist --out review
  python tools/capture-auditor.py --build dist --out review --lang es --browser chrome
The input folder must include the built studio and checkpoints/auditor-{en,es}.json.
Existing MP4s are replaced after their new encodes finish. Microphone/camera are unused.
"""
import argparse
import asyncio
import base64
import contextlib
import functools
import http.server
import shutil
import tempfile
import threading
import time
from pathlib import Path

FPS = 20
VIEWPORT = {'width': 1280, 'height': 720}
# A capture-only pointer and Web Audio monitor. No game choices or story state are injected.
MONITOR = """() => {
  document.documentElement.style.zoom = '.84';
  const pointer = document.createElement('span');
  pointer.setAttribute('aria-hidden', 'true');
  pointer.style.cssText = 'position:fixed;display:none;z-index:99999;width:17px;height:22px;pointer-events:none;filter:drop-shadow(1px 1px 2px black)';
  pointer.innerHTML = '<svg viewBox="0 0 18 24"><path d="M1 1L16 14L9 14L12 21L9 23L6 16L1 21Z" fill="white" stroke="#1b1b17" stroke-width="1.4"/></svg>';
  document.body.append(pointer);
  document.addEventListener('pointermove', e => {
    pointer.style.display='block';
    pointer.style.left=e.clientX/.84+'px';
    pointer.style.top=e.clientY/.84+'px';
  });
  const Native = window.AudioContext;
  window.AudioContext = class extends Native {
    constructor(...args) {
      super(...args);
      const bus = this.createMediaStreamDestination();
      const recorder = new MediaRecorder(bus.stream);
      const chunks = [];
      recorder.ondataavailable = e => chunks.push(e.data);
      const recorded = new Promise((resolve, reject) => {
        recorder.onerror = e => reject(new Error(e.error?.message || 'Game audio recording failed'));
        recorder.onstop = () => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result.split(',')[1]);
          reader.onerror = () => reject(reader.error);
          reader.readAsDataURL(new Blob(chunks, {type:recorder.mimeType}));
        };
      });
      window.noraCapture = {context:this, bus, recorder, recorded};
    }
  };
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function(node,...args) {
    const cap = window.noraCapture;
    if(cap && node === cap.context.destination) connect.call(this,cap.bus,...args);
    return connect.call(this,node,...args);
  };
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextlib.contextmanager
def serve(folder):
    handler = functools.partial(QuietHandler, directory=str(folder))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            worker.join()


async def end_process(proc):
    if proc.returncode is None:
        with contextlib.suppress(ProcessLookupError):
            proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), 3)
        except asyncio.TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()


async def play(page, game, frame):
    async def approach(control, click=True):
        el = game.locator('#' + control)
        await el.scroll_into_view_if_needed()
        rect = await el.bounding_box()
        if not rect:
            raise RuntimeError(f'Invisible game control: {control}')
        x, y = rect['x'] + rect['width'] * .53, rect['y'] + rect['height'] * .52
        await page.mouse.move(x, y, steps=18)
        if click:
            await page.mouse.click(x, y)

    await asyncio.sleep(2.4)
    await approach('audit-open')
    await asyncio.sleep(2.2)
    await approach('audit-warning')
    await asyncio.sleep(2.1)
    await approach('audit-warning')
    await game.locator('.delivery-stamp').filter(has_text='2 / 3').wait_for()
    await asyncio.sleep(.75)
    await page.mouse.move(425, 520, steps=15)
    await asyncio.sleep(1.4)
    await approach('audit-third', click=False)
    await game.locator('#audit-bug[open]').wait_for(timeout=4000)
    await page.keyboard.press('Alt+3')
    await asyncio.sleep(7)
    await approach('audit-close')
    await game.locator('#audit-advance').wait_for()
    await frame.evaluate('scrollTo(0,0)')
    await page.keyboard.press('Alt+1')
    await asyncio.sleep(3.6)


async def frame_sequence(page, performance, encoder):
    began = time.monotonic()
    count, previous = 0, None
    while True:
        shot = await page.screenshot(type='jpeg', quality=88)
        tick = int((time.monotonic() - began) * FPS)
        while count < tick and previous:
            encoder.stdin.write(previous)
            await encoder.stdin.drain()
            count += 1
        encoder.stdin.write(shot)
        await encoder.stdin.drain()
        previous = shot
        count += 1
        if performance.done():
            await performance
            return count
        await asyncio.sleep(max(0, began + count / FPS - time.monotonic()))


async def record(browser, server, build, temp, output, lang, ffmpeg):
    page = await browser.new_page(viewport=VIEWPORT, device_scale_factor=1,
                                  reduced_motion='no-preference')
    page.set_default_timeout(8000)
    try:
        await page.goto(f'{server}/stream.html?frame=wide&lang={lang}', wait_until='networkidle')
        await page.locator('#run').click()
        game = page.frame_locator('#game')
        await game.locator('#save-file').set_input_files(str(build / 'checkpoints' / f'auditor-{lang}.json'))
        await game.locator('#audit-open').wait_for()
        frame = await (await page.locator('#game').element_handle()).content_frame()
        if not frame:
            raise RuntimeError('Cannot attach to the game frame')
        await frame.evaluate(MONITOR)
        await game.locator('#sound').click()
        await frame.evaluate('scrollTo(0,0)')
        await page.mouse.move(420, 360)

        silent = temp / f'{lang}-video.mp4'
        ffargs = [ffmpeg, '-nostdin', '-hide_banner', '-loglevel', 'error', '-y']
        encoder = await asyncio.create_subprocess_exec(
            *ffargs, '-f', 'image2pipe', '-framerate', str(FPS), '-vcodec', 'mjpeg',
            '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '2', '-crf', '20',
            '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', str(silent),
            stdin=asyncio.subprocess.PIPE)
        performance = None
        try:
            await frame.evaluate('noraCapture.recorder.start()')
            performance = asyncio.create_task(play(page, game, frame))
            count = await asyncio.wait_for(frame_sequence(page, performance, encoder), 100)
            raw = await asyncio.wait_for(frame.evaluate(
                'async()=>{noraCapture.recorder.stop();return await noraCapture.recorded}'), 10)
            encoder.stdin.close()
            if await asyncio.wait_for(encoder.wait(), 30):
                raise RuntimeError('FFmpeg failed to encode gameplay frames')
        finally:
            if performance is not None:
                performance.cancel()
                await asyncio.gather(performance, return_exceptions=True)
            await end_process(encoder)

        audio = temp / f'{lang}-audio.webm'
        audio.write_bytes(base64.b64decode(raw, validate=True))
        filename = f'Game-of-Loans-Auditor-{lang.upper()}.mp4'
        path = temp / filename
        duration = count / FPS
        mux = await asyncio.create_subprocess_exec(
            *ffargs, '-i', str(silent), '-i', str(audio), '-map', '0:v:0', '-map', '1:a:0',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '96k', '-af', 'apad=pad_dur=4',
            '-t', f'{duration:.3f}', '-movflags', '+faststart', str(path))
        try:
            if await asyncio.wait_for(mux.wait(), 45):
                raise RuntimeError('FFmpeg failed to join the recorded game audio and video')
        finally:
            await end_process(mux)
        path.replace(output / filename)
        print(f'{output / filename} · {count} frames at {FPS} fps · {duration:.2f}s', flush=True)
    finally:
        await page.close()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True, help='Compiled studio directory')
    parser.add_argument('--out', type=Path, required=True, help='Destination for review MP4s')
    parser.add_argument('--browser', help='Optional existing Chromium or Chrome executable')
    parser.add_argument('--lang', choices=['en', 'es', 'both'], default='both')
    args = parser.parse_args()
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        parser.exit(2, 'Install Playwright with python -m pip install playwright\n')
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        parser.exit(2, 'FFmpeg with libx264 and AAC must be on PATH.\n')
    build, output = args.build.resolve(), args.out.resolve()
    languages = ['en', 'es'] if args.lang == 'both' else [args.lang]
    inputs = ['stream.html', 'index.html', 'nora-booth.html',
              *(f'checkpoints/auditor-{lang}.json' for lang in languages)]
    for name in inputs:
        if not (build / name).is_file():
            parser.exit(2, f'Missing compiled input: {build / name}\n')
    output.mkdir(parents=True, exist_ok=True)
    launch = {'args': ['--autoplay-policy=no-user-gesture-required']}
    if args.browser:
        launch['executable_path'] = shutil.which(args.browser) or args.browser
    with serve(build) as server, tempfile.TemporaryDirectory(dir=output) as tmp:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(**launch)
            try:
                for lang in languages:
                    await record(browser, server, build, Path(tmp), output, lang, ffmpeg)
            finally:
                await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
