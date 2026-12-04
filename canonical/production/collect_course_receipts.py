"""Collect existing final media verification receipts; do not re-render or decode."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--renderer-sha256", required=True)
    parser.add_argument("--output-name", default="pipeline-production-receipt.json")
    args = parser.parse_args()
    production = args.production
    manifest_path = production / "script.json"
    assert digest(manifest_path) == args.manifest_sha256, "Frozen manifest changed"
    renderer = production / "pipeline" / "render_course.py"
    assert digest(renderer) == args.renderer_sha256, "Renderer changed"
    manifest = json.loads(manifest_path.read_text("utf-8-sig"))
    assert manifest["frozen"] is True
    films = manifest["films"]
    total = manifest["total_per_language"]
    assert type(total) is int and total > 0
    expected = {(language, part) for language in ("en", "es") for part in range(1, total + 1)}
    assert len(films) == len(expected)
    assert len({film["key"] for film in films}) == len(films)
    assert {(film["language"], film["part"]) for film in films} == expected
    assert all(film["total"] == total for film in films)
    scene_count = sum(len(film["scenes"]) for film in films)
    expected_rosters = sum(bool(scene.get("roster")) for film in films for scene in film["scenes"])
    results, rosters = [], []
    for film in films:
        out = production / "outputs" / film["key"]
        receipt_path = out / "render_receipt.json"
        receipt = json.loads(receipt_path.read_text("utf-8"))
        film_sha = hashlib.sha256(canonical(film)).hexdigest()
        assert receipt["film"] == film["key"]
        assert receipt["release_id"] == manifest["release_id"]
        assert receipt["course_title"] == manifest["course_title"][film["language"]]
        context = {"release_id": manifest["release_id"], "course_title": manifest["course_title"][film["language"]]}
        assert receipt["render_context_sha256"] == hashlib.sha256(canonical(context)).hexdigest()
        owner = json.loads((out / "owner.json").read_text("utf-8"))
        assert owner == {"owner": "prison-money-case-files-renderer/1", "film": film["key"], "release": manifest["release_id"]}
        assert receipt["film_sha256"] == film_sha, (film["key"], "film changed")
        # A later global manifest can retain this exact film unchanged. Keep the
        # original receipt provenance and require exact current film identity.
        assert len(receipt["manifest_sha256"]) == 64
        assert receipt["renderer_sha256"] == args.renderer_sha256
        assert receipt["full_decode_pass"] is True and receipt["faststart"] is True
        assert receipt["decoded_peak_db"] < -0.01
        assert (receipt["width"], receipt["height"], receipt["fps"]) == (1080, 1920, 24)
        assert (receipt["video_codec"], receipt["audio_codec"], receipt["audio_hz"], receipt["channels"]) == ("h264", "aac", 48000, 2)
        checked = {}
        for name, hash_key in (("short.mp4", "video_sha256"), ("captions.srt", "srt_sha256"), ("captions.vtt", "vtt_sha256"), ("encoded-check.jpg", "encoded_contact_sha256")):
            path = out / name
            value = digest(path)
            assert value == receipt[hash_key], (film["key"], name, "changed after verification")
            checked[name] = {"sha256": value, "bytes": path.stat().st_size}
        assert (out / "short.mp4").stat().st_size == receipt["bytes"]
        for name in ("Cover.jpg", "Cover.png", "Narration.txt", "timed.json", "caption-cues.json", "voice-receipt.json", "graphics-receipt.json", "encode-receipt.json", "decode-check.txt", "encoded-check.base64.txt"):
            path = out / name
            assert path.stat().st_size > 0
            checked[name] = {"sha256": digest(path), "bytes": path.stat().st_size}
        for path in out.glob("encoded-detail-*"):
            assert path.stat().st_size > 0
            checked[path.name] = {"sha256": digest(path), "bytes": path.stat().st_size}
        timed = json.loads((out / "timed.json").read_text("utf-8"))
        cues = json.loads((out / "caption-cues.json").read_text("utf-8"))
        assert len(timed) == len(film["scenes"]) == receipt["scenes"]
        assert len(cues) == receipt["caption_cues"]
        assert " ".join(cue["text"] for cue in cues) == " ".join(scene["speak"] for scene in film["scenes"])
        for index, scene in enumerate(film["scenes"]):
            if scene.get("roster"):
                assert 1 <= len(scene["roster"]) <= 14
                assert timed[index]["dur"] >= float(scene.get("min_duration", scene.get("minimum_seconds", 2.5)))
                frame = out / f"encoded-roster-{index + 1:02d}.jpg"
                assert frame.stat().st_size > 5000
                rosters.append({"film": film["key"], "scene": scene["id"], "names": len(scene["roster"]), "seconds": timed[index]["dur"], "font_pixels": 44, "encoded_frame": str(frame), "sha256": digest(frame)})
        results.append({"output": str(out), "receipt_sha256": digest(receipt_path), "receipt_uses_current_global_manifest": receipt["manifest_sha256"] == args.manifest_sha256, "verification": receipt, "artifacts": checked})
    assert sum(item["verification"]["scenes"] for item in results) == scene_count
    assert len(rosters) == expected_rosters
    languages = {}
    for language in ("en", "es"):
        group = [item["verification"] for item in results if item["verification"]["language"] == language]
        languages[language] = {"films": len(group), "seconds": round(sum(item["seconds"] for item in group), 6), "mp4_bytes": sum(item["bytes"] for item in group), "caption_cues": sum(item["caption_cues"] for item in group)}
    report = {"schema": "prison-money-course-production/1", "status": "complete", "created_utc": datetime.now(timezone.utc).isoformat(), "production": str(production), "manifest_sha256": args.manifest_sha256, "renderer_sha256": args.renderer_sha256, "films": len(results), "scenes": scene_count, "sources": len(manifest["sources"]), "languages": languages, "mp4_bytes": sum(item["verification"]["bytes"] for item in results), "seconds_min": min(item["verification"]["seconds"] for item in results), "seconds_max": max(item["verification"]["seconds"] for item in results), "all_full_decode_pass": True, "all_faststart": True, "all_current_file_hashes_match_verification": True, "caption_timing": "Phrase estimates within verified scene narration; not word-aligned.", "synthetic_narration": True, "original_schematic_art": True, "no_spend": True, "rosters": rosters, "results": results}
    report["release_id"] = manifest["release_id"]
    report["course_title"] = manifest["course_title"]
    report["total_per_language"] = total
    report["all_current_film_hashes_match_verification"] = True
    report["all_current_branding_contexts_match_verification"] = True
    report["receipt_manifest_sha256_values"] = sorted({item["verification"]["manifest_sha256"] for item in results})
    report["unchanged_film_receipts_reused"] = sum(not item["receipt_uses_current_global_manifest"] for item in results)
    report["verification_reuse_rule"] = "Existing full decodes are reused only when the current film content hash, series branding context, renderer hash, and current artifact hashes match the original verification receipt. Original manifest provenance is retained."
    assert Path(args.output_name).name == args.output_name and args.output_name.endswith(".json")
    target = production / args.output_name
    with target.open("xb") as stream:
        stream.write(canonical(report))
    print(json.dumps({"path": str(target), "sha256": digest(target), "bytes": target.stat().st_size, "films": len(films), "scenes": scene_count, "languages": languages, "mp4_bytes": report["mp4_bytes"], "seconds_min": report["seconds_min"], "seconds_max": report["seconds_max"]}), flush=True)


if __name__ == "__main__":
    main()

