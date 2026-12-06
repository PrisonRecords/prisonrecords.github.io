#!/usr/bin/env python3
"""Verify all three packed pages and APK signature, optionally install on an explicit emulator."""
import argparse
from pathlib import Path
import subprocess
import struct
import time
from xml.etree import ElementTree
from zipfile import ZipFile

PACKAGE = 'net.gameofloans.play'
SOURCE = Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--build-tools', required=True, type=Path)
    parser.add_argument('--adb', default='adb')
    parser.add_argument('--port', default='5037')
    parser.add_argument('--emulator', help='Explicit local SDK emulator serial, such as emulator-5554')
    args = parser.parse_args()
    def tool(name):
        for suffix in ('', '.exe', '.bat'):
            candidate = args.build_tools / (name + suffix)
            if candidate.is_file(): return str(candidate.resolve())
        parser.error(f'Missing {name} in Android build-tools directory')
    def call(*cmd, timeout=120):
        return subprocess.run([str(x) for x in cmd], check=True, timeout=timeout,
                              capture_output=True, text=True).stdout
    bridge = b'<script>\n' + (SOURCE/'mobile-bridge.js').read_bytes().replace(b'\r\n',b'\n') + b'\n</script>\n'
    with ZipFile(args.apk) as package:
        for page in ['index.html', 'harbor.html', 'offices.html']:
            doc = package.read('assets/'+page).replace(b'\r\n',b'\n')
            expected = (args.assets/page).read_bytes().replace(b'\r\n',b'\n')
            if doc.count(bridge) != 1 or doc.replace(bridge,b'',1) != expected:
                raise SystemExit('Mismatch in '+page)
    print('All three compiled pages match the Android assets.')
    print(call(tool('apksigner'), 'verify', '--verbose', '--print-certs', args.apk))
    call(tool('zipalign'), '-c', '4', args.apk)
    permission_dump = call(tool('aapt2'), 'dump', 'permissions', args.apk)
    if permission_dump.strip() != 'package: ' + PACKAGE:
        raise SystemExit('Unexpected Android permissions or package name: '+permission_dump)
    print('ZIP alignment and empty permission list verified.')
    if not args.emulator: return
    if not (args.emulator.startswith('emulator-') and args.emulator[9:].isdigit()):
        parser.error('The on-device check accepts an explicit local emulator serial only.')
    def adb(*args2): return call(args.adb,'-P',args.port,'-s',args.emulator,*args2)
    if adb('shell','getprop','ro.kernel.qemu').strip() != '1':
        raise SystemExit('The selected target did not identify itself as an emulator.')
    if adb('shell','getprop','sys.boot_completed').strip() != '1':
        raise SystemExit('Boot the emulator fully before running the check.')
    print(adb('install','-r',args.apk))
    adb('shell','wm','dismiss-keyguard')
    print(adb('shell','am','start','-W','-n',PACKAGE+'/.PlayActivity'))
    until = time.monotonic()+25
    while time.monotonic() < until:
        path='/data/local/tmp/game-of-loans-smoke.xml'
        dump=adb('shell','uiautomator','dump','--compressed',path)
        if 'dumped' not in dump:
            time.sleep(1); continue
        tree=ElementTree.fromstring(adb('shell','cat',path))
        options={n.get('text','') for n in tree.iter('node')} | {n.get('content-desc','') for n in tree.iter('node')}
        if options & {'English','Español'}:
            print('The installed game rendered its bilingual language control in Android WebView.')
            return
        time.sleep(1)
    # Some stock Android WebViews expose only the outer WebView node to UiAutomator.
    # On those emulators, verify a populated scene and a reversible change to the
    # language control using the actual device framebuffer and real touch events.
    def capture():
        raw = subprocess.run([args.adb, '-P', args.port, '-s', args.emulator,
                              'exec-out', 'screencap'], check=True, timeout=90, capture_output=True).stdout
        width, height, fmt = struct.unpack_from('<III', raw)
        if fmt not in (1,2,5) or not width or not height or len(raw) < width * height * 4 + 12:
            raise SystemExit('The test emulator returned an unsupported framebuffer format.')
        return width, height, raw[-width*height*4:]
    density = float(adb('shell','wm','density').strip().splitlines()[-1].split(':')[-1])/160
    def header(frame):
        w,h,data=frame
        y0=min(h-1,round(density*28));y1=min(h,round(density*72))
        x0=round(w*.68)
        return [data[(y*w+x)*4:(y*w+x)*4+3] for y in range(y0,y1,2) for x in range(x0,w,2)]
    until=time.monotonic()+100
    while time.monotonic() < until:
        frame=capture();w,h,data=frame
        # Check the illustrated stage, clear of status bars and controls.
        colors={data[(y*w+x)*4:(y*w+x)*4+3] for y in range(h//8,h//3,5) for x in range(w//10,9*w//10,5)}
        if len(colors)>350: break
        time.sleep(1)
    else: raise SystemExit('The illustrated game did not render in the emulator.')
    focus=adb('shell','dumpsys','window')
    if not any('mCurrentFocus=' in line and PACKAGE in line for line in focus.splitlines()):
        raise SystemExit('The game is not the focused Android window.')
    initial=header(frame)
    def switch():
        adb('shell','input','tap',str(w-round(density*34)),str(round(density*46)))
        time.sleep(2)
        return header(capture())
    def difference(a,b):
        return sum(sum(abs(x-y) for x,y in zip(p,q))>100 for p,q in zip(a,b))
    after=switch();restored=switch()
    if difference(initial,after)<16 or difference(after,restored)<16:
        raise SystemExit('The rendered language control did not react to both test taps.')
    print('Android rendered the illustrated game and responded to two language-control taps.')

if __name__ == '__main__':
    main()
