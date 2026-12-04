"""Join one bounded voice pass and one media pass in a single foreground call.

All child processes are awaited and owned by the foreground command tree.
This is not a daemon or an unmanaged background process. Each subprocess has
its own timeout, and errors propagate to the caller. Voice and render film
lists must be disjoint so the two passes never share mutable input files.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

p=argparse.ArgumentParser(description=__doc__)
for name in ['root','production','manifest','voice-python','graphics-python','qt-python']:
    p.add_argument('--'+name,required=True,type=Path)
p.add_argument('--manifest-sha256',required=True)
p.add_argument('--voice-films',default='')
p.add_argument('--render-films',default='')
p.add_argument('--time-budget',type=float,default=60)
args=p.parse_args()
assert 0<args.time_budget<=60
voice_keys=set(filter(None,args.voice_films.split(',')))
render_keys=set(filter(None,args.render_films.split(',')))
assert voice_keys.isdisjoint(render_keys), 'Concurrent phases must not mutate the same film'
script=args.production/'pipeline/render_course.py'
base=['-B',str(script),'--root',str(args.root),'--production',str(args.production),
      '--manifest',str(args.manifest),'--manifest-sha256',args.manifest_sha256]

def run(command,timeout=90):
    proc=subprocess.Popen(command,cwd=args.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          text=True,encoding='utf-8',errors='replace')
    try:
        out,err=proc.communicate(timeout=timeout)
    except BaseException:
        proc.kill();proc.wait();raise
    if out:print(out,end='',flush=True)
    if err:print(err,end='',flush=True)
    assert proc.returncode==0,(proc.returncode,command)

def voice():
    if voice_keys:
        command=[str(args.voice_python),*base,'--phase','voice','--films',args.voice_films,
                 '--time-budget',str(args.time_budget)]
        run(command,timeout=args.time_budget+45)

def media():
    if render_keys:
        for phase,runtime in [('graphics',args.graphics_python),('preview',args.qt_python),
                              ('render',args.qt_python),('verify',args.graphics_python)]:
            run([str(runtime),*base,'--phase',phase,'--films',args.render_films])
        run([str(args.graphics_python),'-B',str(args.production/'pipeline/export_review_frames.py'),
             '--production',str(args.production),'--films',args.render_films])

with ThreadPoolExecutor(max_workers=2) as pool:
    futures=[pool.submit(voice),pool.submit(media)]
    for future in futures:future.result()

