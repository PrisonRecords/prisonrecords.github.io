"""Split the verified Spanish feature at chapter 05, without editorial cuts.

Plan only: python split_spanish_feature.py --root BASE
Render separately: ... --root BASE --part 1
                   ... --root BASE --part 2
The full feature is read only. A re-encode preserves every source frame and
continuous audio interval; it is not a mathematically lossless video codec.
Only the owned es-feature/tiktok-parts directory is written.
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
import shutil
import struct
import subprocess
import tempfile
import time

SCHEMA = "one-more-day-spanish-feature-parts/1"
FPS, RATE, SCENES = 24, 48000, 56
SOURCE_NAMES = ("short.mp4", "timed.json", "captions.srt",
                "captions.vtt", "render_receipt.json")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_text("utf-8"))


def encoded_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def stamp(ms, sep):
    hours, rest = divmod(ms, 3600000)
    minutes, rest = divmod(rest, 60000)
    seconds, millis = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02}{sep}{millis:03}"


def milliseconds(value):
    h, m, s = value.replace(",", ".").split(":")
    whole, fraction = s.split(".")
    return ((int(h) * 60 + int(m)) * 60 + int(whole)) * 1000 + int(fraction)


def read_cues(path):
    text = path.read_text("utf-8-sig").replace("\r\n", "\n")
    cues = []
    pattern = re.compile(r"^(\d{2}:\d{2}:\d{2}[,.]\d{3}) --> (\d{2}:\d{2}:\d{2}[,.]\d{3})$")
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        lines = block.splitlines()
        for i, line in enumerate(lines):
            if "-->" not in line:
                continue
            match = pattern.fullmatch(line)
            require(match is not None, "Unsupported caption timing")
            cues.append((milliseconds(match[1]), milliseconds(match[2]),
                         "\n".join(lines[i + 1:])))
    require(cues, "No caption cues")
    return cues


def write_cues(path, cues, vtt=False):
    lines = ["WEBVTT", ""] if vtt else []
    for number, (start, stop, body) in enumerate(cues, 1):
        sep = "." if vtt else ","
        lines.extend([str(number), f"{stamp(start, sep)} --> {stamp(stop, sep)}",
                      body, ""])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def faststart(path):
    atoms = {}
    size = path.stat().st_size
    with path.open("rb") as f:
        while f.tell() + 8 <= size:
            start = f.tell()
            length, kind = struct.unpack(">I4s", f.read(8))
            if length == 1:
                length = struct.unpack(">Q", f.read(8))[0]
            elif length == 0:
                length = size - start
            require(length >= 8 and start + length <= size, "Invalid MP4 atom")
            atoms.setdefault(kind, start)
            f.seek(start + length)
    return b"moov" in atoms and b"mdat" in atoms and atoms[b"moov"] < atoms[b"mdat"]


class Budget:
    def __init__(self, seconds):
        self.end = time.monotonic() + seconds

    def run(self, command):
        remaining = self.end - time.monotonic()
        require(remaining > 1, "Command time budget exhausted")
        try:
            result = subprocess.run(command, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    text=True, encoding="utf-8", errors="replace",
                                    timeout=remaining)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Bounded subprocess timed out; output not accepted") from exc
        require(result.returncode == 0,
                f"Command failed ({Path(command[0]).name}): " + result.stderr[-5000:])
        return result

    def probe(self, path):
        result = self.run(["ffprobe", "-v", "error", "-show_streams",
                           "-show_format", "-of", "json", str(path)])
        return json.loads(result.stdout)


def streams(probe):
    video = [s for s in probe["streams"] if s["codec_type"] == "video"]
    audio = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    require(len(video) == len(audio) == 1, "Expected one video and one audio stream")
    v, a = video[0], audio[0]
    require((v["codec_name"], v["width"], v["height"], v["pix_fmt"],
             v["avg_frame_rate"]) == ("h264", 1080, 1920, "yuv420p", "24/1"),
            "Unexpected picture format")
    require((a["codec_name"], int(a["sample_rate"]), a["channels"]) ==
            ("aac", RATE, 2), "Unexpected sound format")
    return v, a


def same_inputs(source, hashes):
    require(all(digest(source / name) == value for name, value in hashes.items()),
            "Source files changed during processing")


def plan(source, budget):
    require(source.is_dir(), "Spanish feature directory is missing")
    require(all((source / n).is_file() for n in SOURCE_NAMES), "Source asset missing")
    hashes = {name: digest(source / name) for name in SOURCE_NAMES}
    rows, receipt = load(source / "timed.json"), load(source / "render_receipt.json")
    require(len(rows) == SCENES and receipt.get("scenes") == SCENES,
            "Expected all 56 verified scenes")
    require(receipt.get("film") == "feature" and receipt.get("language") == "es",
            "Wrong source render receipt")
    require(receipt.get("full_decode_pass") is True and receipt.get("faststart") is True,
            "Source has not passed full render verification")
    peak = receipt.get("decoded_peak_db")
    require(isinstance(peak, (int, float)) and math.isfinite(peak) and -60 < peak < -0.01,
            "Source sound is silent or clipping")
    require(receipt.get("video_sha256") == hashes["short.mp4"],
            "Source video differs from render receipt")
    for ext in ("srt", "vtt"):
        require(receipt.get(ext + "_sha256") == hashes["captions." + ext],
                "Source captions differ from render receipt")
    cues = read_cues(source / "captions.srt")
    require(cues == read_cues(source / "captions.vtt") and len(cues) == SCENES,
            "Source caption pair/count mismatch")
    end = 0.0
    for index, (row, cue) in enumerate(zip(rows, cues)):
        require(row.get("index") == index, "Scene order changed")
        require(abs(float(row["start"]) - end) < 0.000001 and row["dur"] > 0,
                "Scene timeline is not continuous")
        end += float(row["dur"])
        require(abs(end * FPS - round(end * FPS)) < 0.000001,
                "Scene boundary does not align to a video frame")
        expected = " ".join((row.get("speak") or row["body"]).replace("~", " ").split())
        require(" ".join(cue[2].split()) == expected, "Caption text differs from narration")
        require(cue[0] >= round(row["start"] * 1000) and
                cue[1] <= round(end * 1000) and cue[0] < cue[1],
                "Caption crosses its scene boundary")
    require(abs(end - float(receipt["seconds"])) < 0.05, "Source duration mismatch")
    v, a = streams(budget.probe(source / "short.mp4"))
    frames = round(end * FPS)
    require(int(v["nb_frames"]) == frames and abs(float(v["duration"]) - end) < 0.05,
            "Source frame count/duration mismatch")
    require(abs(float(a["duration"]) - end) < 0.06, "Source audio duration mismatch")
    common = {"schema": SCHEMA, "source_files": hashes, "source_seconds": end,
              "source_frames": frames, "source_scene_count": SCENES,
              "source_reference": "video/explain/es-feature/short.mp4"}
    if end <= 600:
        return {**common, "split_needed": False}, rows, cues
    split_index = next((i for i, r in enumerate(rows)
                        if str(r.get("chapter", "")).strip().startswith("05")), None)
    require(split_index is not None and 0 < split_index < SCENES,
            "Chapter 05 boundary is missing")
    boundary = float(rows[split_index]["start"])
    bounds = [(0, split_index, 0.0, boundary), (split_index, SCENES, boundary, end)]
    parts = []
    for number, (first, stop, begin, finish) in enumerate(bounds, 1):
        seconds = finish - begin
        require(3.1 < seconds <= 600, "Part duration is outside the permitted range")
        parts.append({"part": number, "key": f"feature-part-{number}",
                      "source_start_seconds": begin, "source_end_seconds": finish,
                      "source_start_frame": round(begin * FPS),
                      "source_end_frame": round(finish * FPS),
                      "seconds": seconds, "frames": round(seconds * FPS),
                      "source_scene_indices": list(range(first, stop)),
                      "cue_count": stop - first})
    require(parts[0]["source_scene_indices"] + parts[1]["source_scene_indices"] ==
            list(range(SCENES)), "Scene partition omits or repeats content")
    require(sum(p["frames"] for p in parts) == frames, "Frame partition mismatch")
    return {**common, "split_needed": True, "boundary_scene_index": split_index,
            "boundary_chapter": rows[split_index]["chapter"],
            "boundary_seconds": boundary, "plan": parts}, rows, cues


def save_manifest(path, value):
    if path.exists():
        before = path.read_bytes()
        archive = path.parent / "receipt-preimages"
        archive.mkdir(exist_ok=True)
        retained = archive / (hashlib.sha256(before).hexdigest() + ".json")
        if not retained.exists():
            with retained.open("xb") as f:
                f.write(before)
        else:
            require(retained.read_bytes() == before, "Receipt preimage mismatch")
    temporary = path.with_name(".manifest-write-" + str(os.getpid()) + ".json")
    with temporary.open("xb") as f:
        f.write(encoded_json(value))
    os.replace(temporary, path)


def verify_output(video, expected, budget):
    v, a = streams(budget.probe(video))
    require(int(v["nb_frames"]) == expected["frames"], "Part frame count mismatch")
    require(abs(float(v["duration"]) - expected["seconds"]) < 0.05,
            "Part picture duration mismatch")
    require(abs(float(a["duration"]) - expected["seconds"]) < 0.06,
            "Part sound duration mismatch")
    require(faststart(video), "Part is missing faststart")
    checked = budget.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "info",
                          "-xerror", "-i", str(video), "-map", "0:v:0", "-map", "0:a:0",
                          "-af", "astats=metadata=1:reset=0", "-f", "null", os.devnull])
    peaks = [float(x) for x in re.findall(r"Peak level dB:\s*(-?[\d.]+)", checked.stderr)]
    rms = [float(x) for x in re.findall(r"RMS level dB:\s*(-?[\d.]+)", checked.stderr)]
    require(peaks and rms and all(math.isfinite(x) for x in peaks + rms),
            "Missing decoded audio measurements")
    require(-60 < max(peaks) < -0.01 and max(rms) > -60,
            "Part is silent, near-silent, or clipping")
    return {"full_decode_pass": True, "decoded_peak_db": max(peaks),
            "decoded_rms_db": max(rms), "faststart": True, "width": 1080,
            "height": 1920, "fps": FPS, "video_codec": "h264",
            "audio_codec": "aac", "audio_hz": RATE, "channels": 2}


def produce(source, output, planned, number, cues, budget):
    manifest_path = output / "manifest.json"
    if output.exists():
        require(not output.is_symlink() and manifest_path.is_file(),
                "Existing output directory is not owned by this helper")
        manifest = load(manifest_path)
        require(manifest.get("schema") == SCHEMA and
                manifest.get("source_files") == planned["source_files"] and
                manifest.get("plan") == planned["plan"], "Existing split has different inputs")
    else:
        output.mkdir()
        manifest = {**planned, "parts": {}, "complete": False}
        save_manifest(manifest_path, manifest)
    lock = output / ".split.lock"
    try:
        handle = lock.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise RuntimeError("Another split call owns this output; call parts sequentially") from exc
    try:
        with handle:
            handle.write(str(os.getpid()))
        expected = planned["plan"][number - 1]
        prior = manifest["parts"].get(str(number))
        if prior:
            require(prior.get("full_decode_pass") is True, "Prior part verification incomplete")
            for info in prior["files"].values():
                file = output / info["name"]
                require(file.is_file() and digest(file) == info["sha256"],
                        "Prior accepted output changed")
            print(json.dumps({"part": number, "reused": True, "complete": manifest["complete"]}))
            return
        names = {ext: expected["key"] + "." + ext for ext in ("mp4", "jpg", "srt", "vtt")}
        require(not any((output / name).exists() for name in names.values()),
                "Unreceipted final output exists; inspect it before retrying")
        with tempfile.TemporaryDirectory(prefix=f".part-{number}-", dir=output) as directory:
            staging = Path(directory)
            video = staging / names["mp4"]
            begin, finish = expected["source_start_seconds"], expected["source_end_seconds"]
            graph = (f"[0:v:0]trim=start_frame={expected['source_start_frame']}:"
                     f"end_frame={expected['source_end_frame']},setpts=PTS-STARTPTS[v];"
                     f"[0:a:0]atrim=start_sample={round(begin * RATE)}:"
                     f"end_sample={round(finish * RATE)},asetpts=PTS-STARTPTS[a]")
            budget.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-n",
                        "-i", str(source / "short.mp4"), "-filter_complex", graph,
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-r", str(FPS), "-c:a", "aac", "-b:a", "128k",
                        "-ar", str(RATE), "-ac", "2", "-movflags", "+faststart",
                        "-map_metadata", "-1", str(video)])
            verification = verify_output(video, expected, budget)
            cover = staging / names["jpg"]
            budget.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-n",
                        "-ss", "3.1", "-i", str(video), "-frames:v", "1",
                        "-q:v", "2", "-update", "1", str(cover)])
            image_streams = budget.probe(cover)["streams"]
            require(image_streams[0]["width"] == 1080 and image_streams[0]["height"] == 1920,
                    "Cover is not full portrait")
            require(cover.read_bytes()[:3] == b"\xff\xd8\xff", "Cover is not JPEG")
            offset = round(begin * 1000)
            selected = [(cues[i][0] - offset, cues[i][1] - offset, cues[i][2])
                        for i in expected["source_scene_indices"]]
            require(len(selected) == expected["cue_count"] and selected[0][0] >= 0 and
                    selected[-1][1] <= round(expected["seconds"] * 1000),
                    "Shifted caption bounds/count mismatch")
            write_cues(staging / names["srt"], selected)
            write_cues(staging / names["vtt"], selected, vtt=True)
            require(read_cues(staging / names["srt"]) == selected ==
                    read_cues(staging / names["vtt"]), "Shifted captions changed")
            same_inputs(source, planned["source_files"])
            files = {ext: {"name": name, "sha256": digest(staging / name),
                           "bytes": (staging / name).stat().st_size,
                           "repository_path": "es/media/" + name}
                     for ext, name in names.items()}
            receipt = {**expected, **verification, "files": files,
                       "cover_offset_seconds": 3.1, "caption_offset_seconds": begin,
                       "synthetic_narration": True, "language": "es", "no_spend": True,
                       "editorial_content_changed": False}
            for name in names.values():
                os.replace(staging / name, output / name)
            manifest["parts"][str(number)] = receipt
            manifest["complete"] = set(manifest["parts"]) == {"1", "2"}
            if manifest["complete"]:
                accepted = [manifest["parts"][n] for n in ("1", "2")]
                require(sum(p["cue_count"] for p in accepted) == SCENES and
                        sum(p["frames"] for p in accepted) == planned["source_frames"],
                        "Combined parts do not preserve the full feature")
                for part in accepted:
                    for info in part["files"].values():
                        require(digest(output / info["name"]) == info["sha256"],
                                "Accepted output changed before completion")
            save_manifest(manifest_path, manifest)
            print(json.dumps({"part": number, "seconds": expected["seconds"],
                              "frames": expected["frames"], "cue_count": expected["cue_count"],
                              "complete": manifest["complete"], "files": files},
                             ensure_ascii=False))
    finally:
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--part", type=int, choices=(1, 2),
                        help="Omit for a read-only plan; run each part separately")
    parser.add_argument("--budget-seconds", type=float, default=260,
                        help="Total bounded subprocess budget, maximum 285 seconds")
    args = parser.parse_args()
    require(30 <= args.budget_seconds <= 285, "Budget must be between 30 and 285 seconds")
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Installed ffmpeg tools missing")
    source = args.root.resolve() / "video" / "explain" / "es-feature"
    budget = Budget(args.budget_seconds)
    planned, rows, cues = plan(source, budget)
    if not planned["split_needed"] or args.part is None:
        print(json.dumps(planned, ensure_ascii=False, indent=2))
        return
    output = source / "tiktok-parts"
    require(output.resolve().parent == source.resolve(), "Output path escapes the feature directory")
    produce(source, output, planned, args.part, cues, budget)


if __name__ == "__main__":
    main()

