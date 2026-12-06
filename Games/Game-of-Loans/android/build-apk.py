#!/usr/bin/env python3
"""Package generated HTML assets into a signed, offline, universal Android APK."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent

def run(command, **options):
    subprocess.run([str(arg) for arg in command], check=True, **options)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True, help='Folder containing the compiled index.html, harbor.html and offices.html')
    parser.add_argument('--out', type=Path, required=True, help='Path for the signed APK')
    parser.add_argument('--sdk', type=Path, default=os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT'))
    parser.add_argument('--build-tools', default='35.0.0')
    parser.add_argument('--platform', default='android-35')
    parser.add_argument('--keystore', type=Path, required=True)
    parser.add_argument('--alias', required=True)
    parser.add_argument('--ecj', type=Path, help='Optional Eclipse compiler JAR for a Java runtime without javac')
    parser.add_argument('--temp-parent', type=Path, help='Location for temporary build intermediate files')
    args = parser.parse_args()
    if not args.sdk or not args.keystore.is_file() or not (args.assets/'index.html').is_file():
        parser.error('Supply an Android SDK, an existing signing keystore, and the compiled HTML assets.')
    if not os.getenv('GAME_APK_STORE_PASSWORD'):
        parser.error('Set GAME_APK_STORE_PASSWORD in your environment before building.')
    tools = args.sdk / 'build-tools' / args.build_tools
    android = (args.sdk / 'platforms' / args.platform / 'android.jar').resolve()
    if not android.is_file(): parser.error('The requested Android SDK platform is missing.')
    def tool(name):
        for suffix in ('.exe', '.bat', '') if os.name == 'nt' else ('',):
            executable = tools / (name + suffix)
            if executable.exists(): return executable.resolve()
        parser.error(f'Android build tool {name} was not found in {tools}')
    args.out = args.out.resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='gameofloans-android-', dir=args.temp_parent) as tmp:
        work = Path(tmp); assets = work/'assets'; assets.mkdir()
        bridge = '<script>\n' + (HERE/'mobile-bridge.js').read_text(encoding='utf-8') + '\n</script>'
        for name in ('index.html', 'harbor.html', 'offices.html'):
            src = args.assets/name
            if not src.is_file(): parser.error(f'The release is missing {name} in {args.assets}')
            doc = src.read_text(encoding='utf-8')
            if '</head>' not in doc: raise ValueError(f'Missing head in {name}')
            (assets/name).write_text(doc.replace('</head>',bridge+'\n</head>',1),encoding='utf-8')
        compiler = tool('aapt2')
        resources = work/'resources.zip'; unsigned = work/'unsigned.apk'
        run([compiler, 'compile', '--dir', HERE/'res', '-o', resources])
        run([compiler, 'link', '-o', unsigned, '--manifest', HERE/'AndroidManifest.xml',
             '-I', android, '-A', assets, resources])
        classes = work/'classes'; classes.mkdir()
        sources = sorted((HERE/'src').rglob('*.java'))
        boot_classpath = str(android) + os.pathsep + str((tools/'core-lambda-stubs.jar').resolve())
        if args.ecj:
            run(['java', '-jar', args.ecj, '-1.8', '-nowarn', '-bootclasspath', boot_classpath, '-d', classes, *sources])
        else:
            run(['javac', '-source', '8', '-target', '8', '-encoding', 'UTF-8', '-bootclasspath', boot_classpath,
                 '-d', classes, *sources])
        dex = work/'dex'; dex.mkdir()
        run([tool('d8'), '--min-api', '26', '--release', '--lib', android,
             '--output', dex, *sorted(classes.rglob('*.class'))])
        with zipfile.ZipFile(unsigned, 'a') as z:
            z.write(dex/'classes.dex', 'classes.dex', compress_type=zipfile.ZIP_DEFLATED)
        aligned = work/'aligned.apk'; checked = work/'signed.apk'
        run([tool('zipalign'), '-f', '4', unsigned, aligned])
        keypass = 'GAME_APK_KEY_PASSWORD' if os.getenv('GAME_APK_KEY_PASSWORD') else 'GAME_APK_STORE_PASSWORD'
        run([tool('apksigner'), 'sign', '--ks', args.keystore, '--ks-key-alias', args.alias,
             '--ks-pass', 'env:GAME_APK_STORE_PASSWORD', '--key-pass', f'env:{keypass}',
             '--v4-signing-enabled', 'false', '--out', checked, aligned])
        run([tool('apksigner'), 'verify', '--verbose', '--print-certs', checked])
        run([tool('zipalign'), '-c', '4', checked])
        shutil.copyfile(checked, args.out)
    print(args.out)

if __name__ == '__main__':
    main()
