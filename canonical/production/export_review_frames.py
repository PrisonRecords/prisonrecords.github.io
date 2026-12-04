"""Export existing verified contact sheets and selected decoded review frames."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_base64(path):
    target = path.with_name(path.stem + ".base64.txt")
    target.write_bytes(base64.b64encode(path.read_bytes()) + b"\n")
    return str(target)


parser = argparse.ArgumentParser()
parser.add_argument("--production", type=Path, required=True)
parser.add_argument("--films", required=True)
args = parser.parse_args()
manifest = json.loads((args.production / "script.json").read_text("utf-8-sig"))
assert manifest["frozen"] is True and manifest["release_id"] in {"course-canonical-prototype-20261203", "course-canonical-nine-20261203"}
films = {film["key"]: film for film in manifest["films"]}
for key in args.films.split(","):
    out = args.production / "outputs" / key
    receipt = json.loads((out / "render_receipt.json").read_text("utf-8"))
    assert receipt["film"] == key and receipt["release_id"] == manifest["release_id"]
    film = films[key]
    film_bytes = (json.dumps(film, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    assert hashlib.sha256(film_bytes).hexdigest() == receipt["film_sha256"]
    roster_scenes = {index + 1 for index, scene in enumerate(film["scenes"]) if scene.get("roster")}
    video = out / "short.mp4"
    assert digest(video) == receipt["video_sha256"]
    contact = out / "encoded-check.jpg"
    assert digest(contact) == receipt["encoded_contact_sha256"]
    result = {"phase": "review-export", "film": key, "contact_base64": export_base64(contact), "details": []}
    # Full-size encoded frames cover the mechanism, condition and attribution.
    detail_scenes = {film['part']: tuple(sorted({1, (len(film['scenes'])+1)//2, len(film['scenes'])}))}
    for scene_number in sorted(set(detail_scenes[receipt["part"]]) | roster_scenes):
        assert 1 <= scene_number <= receipt["scenes"]
        frame_number = receipt["encoded_sample_frames"][scene_number - 1]
        target = out / f"encoded-detail-{scene_number:02d}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                        "-vf", f"select=eq(n\\,{frame_number})", "-frames:v", "1", "-q:v", "2", str(target)],
                       check=True, timeout=30, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert target.stat().st_size > 5000
        result["details"].append({"scene": scene_number, "frame": frame_number, "path": str(target),
                                  "sha256": digest(target), "base64": export_base64(target)})
        if scene_number in roster_scenes:
            # The collector requires a distinctly named, exact encoded roster
            # frame. Reuse these decoded bytes; do not render an illustration.
            roster = out / f"encoded-roster-{scene_number:02d}.jpg"
            roster.write_bytes(target.read_bytes())
            result.setdefault("rosters", []).append({"scene": scene_number, "path": str(roster),
                "sha256": digest(roster), "base64": export_base64(roster)})
    print(json.dumps(result), flush=True)

