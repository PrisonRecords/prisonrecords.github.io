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
for key in args.films.split(","):
    out = args.production / "outputs" / key
    receipt = json.loads((out / "render_receipt.json").read_text("utf-8"))
    assert receipt["film"] == key and receipt["release_id"] == "course-cases-20261203"
    video = out / "short.mp4"
    assert digest(video) == receipt["video_sha256"]
    contact = out / "encoded-check.jpg"
    assert digest(contact) == receipt["encoded_contact_sha256"]
    result = {"phase": "review-export", "film": key, "contact_base64": export_base64(contact), "details": []}
    # Scope language in Case 1; three named voters in Case 4, both languages.
    scene_number = {1: 4, 4: 3}.get(receipt["part"])
    if scene_number:
        frame_number = receipt["encoded_sample_frames"][scene_number - 1]
        target = out / f"encoded-detail-{scene_number:02d}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                        "-vf", f"select=eq(n\\,{frame_number})", "-frames:v", "1", "-q:v", "2", str(target)],
                       check=True, timeout=30, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert target.stat().st_size > 5000
        result["details"].append({"scene": scene_number, "frame": frame_number, "path": str(target),
                                  "sha256": digest(target), "base64": export_base64(target)})
    print(json.dumps(result), flush=True)
