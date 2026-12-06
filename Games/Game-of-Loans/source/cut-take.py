"""Make a master or a clip from a 32:9 edit-master recording. Requires FFmpeg."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

def cut(args):
    if not args.input.is_file():
        raise ValueError("Input recording not found.")
    if args.output.exists():
        raise ValueError("Output already exists. Choose a new filename.")
    if not all(shutil.which(tool) for tool in ("ffprobe", "ffmpeg")):
        raise ValueError("This optional editor needs ffmpeg and ffprobe on PATH.")
    if not math.isfinite(args.start) or args.start < 0 or (args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0)):
        raise ValueError("Use a nonnegative start time and a positive clip duration.")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration", "-of", "json", str(args.input)])
    info = json.loads(probe)
    w, h = (info["streams"][0][key] for key in ("width", "height"))
    end = float(info["format"]["duration"])
    if args.start >= end or args.duration is not None and args.start + args.duration > end + .1:
        raise ValueError("The selected clip extends past the recording.")
    if abs(w/h - 32/9) > .02:
        raise ValueError("Use a 32:9 Edit master recording, cropped to the stage without browser controls.")
    # The game occupies the left half. Nora's 4:3 image sits in the center of the right half.
    graph = "[0:v]split=2[left][right];[left]crop=iw/2:ih:0:0,setsar=1[g];[right]crop=3*iw/8:ih:9*iw/16:0,setsar=1[n];"
    if args.vertical:
        # Preserve every choice and receipt in the original game image. Position above the speaker.
        graph += ("[g]scale=1080:608,pad=1080:1920:0:304:color=0x171a20[back];"
                  "[n]scale=840:630[avatar];[back][avatar]overlay=120:998")
    else:
        graph += ("[g]scale=1920:1080[back];[n]scale=316:238[avatar];"
                  "[back][avatar]overlay=1580:88")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-ss", str(args.start), "-i", str(args.input)]
    if args.duration is not None:
        cmd.extend(["-t", str(args.duration)])
    cmd.extend(["-filter_complex_threads","2","-filter_complex",graph+"[v]", "-map","[v]","-map","0:a:0?",
                "-c:v","libx264","-threads","4","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                "-c:a","aac","-b:a","192k","-movflags","+faststart",str(args.output)])
    subprocess.run(cmd,check=True)
    print(args.output)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--start",type=float,default=0,help="Start time in seconds")
    p.add_argument("--duration",type=float,help="Selected duration in seconds")
    p.add_argument("--vertical",action="store_true",help="Export a 9:16 clip")
    try: cut(p.parse_args())
    except (ValueError,OSError,subprocess.CalledProcessError,IndexError,KeyError) as exc:
        sys.exit(str(exc))
