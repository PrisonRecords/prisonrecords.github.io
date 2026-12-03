"""Add verified two-part Spanish feature downloads to the existing base package.

Standard-library only. No network calls, git commands, account changes, or
publication. Run after package_spanish.py, once both split parts are complete.
The nine-film count, 146-scene count, and series duration stay unchanged.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import posixpath
import re
import shutil
import sys

sys.dont_write_bytecode = True
SPLIT_SCHEMA = "one-more-day-spanish-feature-parts/1"
RELEASE_SCHEMA = "one-more-day-spanish-publication/1"
BOUNDARY_SECONDS = 347.0
EXPECTED_TOOLS = {
    "package_spanish.py": "832ff212256d94b807fb262b2706b52450a4e7ce39c289368e98654474c71ede",
    "render_spanish_chunks.py": "974f9c2bec49909815b3d66fbeabe7cad7aa24fe50438e9e280bbf0f47cde342",
    "split_spanish_feature.py": "fc3465d1fa2ea60f5db9afb343ee06a9737d0bdafc06dd77f43d49067f4d9e8b",
}
SOURCE_FILES = {"short.mp4", "timed.json", "captions.srt", "captions.vtt", "render_receipt.json"}
EDITED = ("es/README.md", "es/films/feature.md", "es/source/release.json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_text("utf-8-sig"))


def load_package(scripts):
    path = scripts / "package_spanish.py"
    require(path.is_file() and not path.is_symlink(), "Missing package generator.")
    require(digest(path) == EXPECTED_TOOLS["package_spanish.py"], "Package generator changed; review it before running.")
    spec = importlib.util.spec_from_file_location("_spanish_base_package", path)
    require(spec and spec.loader, "Cannot load the package generator.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def base_file_names(pkg):
    return (
        {"es/README.md", "es/source/series.json", "tools/render_spanish.py"}
        | {f"es/films/{key}.md" for key in pkg.COUNTS}
        | {f"es/media/{key}.{ext}" for key in pkg.COUNTS for ext in ("mp4", "jpg", "srt", "vtt")}
    )


def validate_base(repo, pkg):
    require((repo / ".git").exists(), "Destination must be the existing checkout.")
    originals = {}
    for relative in EDITED:
        path = repo / relative
        require(path.is_file() and not path.is_symlink(), "Base publication file missing: " + relative)
        originals[relative] = path.read_bytes()
    release = json.loads(originals["es/source/release.json"].decode("utf-8"))
    require(release.get("schema") == RELEASE_SCHEMA, "Unexpected base publication receipt.")
    require(release.get("film_count") == 9 and release.get("scene_count") == 146, "Unexpected series counts.")
    require("feature_distribution_parts" not in release, "Feature parts have already been added.")
    require(release.get("language") == "es" and release.get("no_spend") is True, "Unexpected base provenance.")
    entries = release.get("files", [])
    require(len(entries) == 48 and {e["path"] for e in entries} == base_file_names(pkg),
            "Expected the unchanged 49-file base publication, including its release receipt.")
    for entry in entries:
        pkg.safe_relative(entry["path"])
        current = pkg.file_info(repo / entry["path"], entry["path"])
        require(current == entry, "Base public file changed: " + entry["path"])
    require(all(release.get("checks", {}).values()), "Base publication verification has not passed.")
    for entry in release.get("updated_documents", []):
        pkg.safe_relative(entry["path"])
        require(digest(repo / entry["path"]) == entry["after_sha256"],
                "English navigation document changed since packaging: " + entry["path"])
    manifest_path = repo / "es/source/series.json"
    manifest = load(manifest_path)
    require(digest(manifest_path) == release["series_manifest_sha256"], "Public source manifest changed.")
    require(manifest.get("language") == "es" and manifest.get("schema") == pkg.SCHEMA, "Unexpected source manifest.")
    films = manifest.get("films", [])
    require(len(films) == 9 and {f["key"] for f in films} == set(pkg.COUNTS), "Expected all nine films.")
    require(sum(len(f["scenes"]) for f in films) == 146, "Expected all 146 scenes.")
    timing = {f["key"]: f for f in release["films"]}
    require(set(timing) == set(pkg.COUNTS), "Missing film duration metadata.")
    require(abs(sum(float(x["seconds"]) for x in timing.values()) - release["total_seconds"]) < 0.001,
            "Series duration mismatch.")
    return originals, release, manifest, timing


def validate_parts(root, repo, pkg, manifest, timing):
    source = root / "video/explain/es-feature"
    receipt_path = source / "tiktok-parts/manifest.json"
    require(receipt_path.is_file() and not receipt_path.is_symlink(), "Completed feature split manifest is missing.")
    receipt_bytes = receipt_path.read_bytes()
    split = json.loads(receipt_bytes.decode("utf-8"))
    require(split.get("schema") == SPLIT_SCHEMA and split.get("complete") is True
            and split.get("split_needed") is True, "Both verified feature parts are required.")
    require(split.get("source_scene_count") == 56 and set(split.get("source_files", {})) == SOURCE_FILES,
            "Unexpected feature split source inventory.")
    require(set(split.get("parts", {})) == {"1", "2"}, "Expected exactly two accepted parts.")
    require(split.get("boundary_scene_index") == 30
            and str(split.get("boundary_chapter", "")).startswith("05")
            and abs(float(split.get("boundary_seconds", -1)) - BOUNDARY_SECONDS) < 0.000001,
            "The approved chapter-05 split boundary changed.")
    for name, expected in split["source_files"].items():
        require(digest(source / name) == expected, "Verified full-feature source changed: " + name)
    require(digest(repo / "es/media/feature.mp4") == split["source_files"]["short.mp4"],
            "Public full feature differs from the split source.")
    for ext in ("srt", "vtt"):
        require(digest(repo / f"es/media/feature.{ext}") == split["source_files"][f"captions.{ext}"],
                "Public full-feature captions differ from the split source.")
    full = timing["feature"]
    require(full["timed_json_sha256"] == split["source_files"]["timed.json"]
            and full["render_receipt_sha256"] == split["source_files"]["render_receipt.json"],
            "Split source receipts differ from the packaged feature.")
    rows = load(source / "timed.json")
    approved = next(f for f in manifest["films"] if f["key"] == "feature")
    require(len(rows) == len(approved["scenes"]) == 56, "Incomplete feature scene mapping.")
    for index, (row, expected) in enumerate(zip(rows, approved["scenes"])):
        require(row.get("index") == expected.get("index") == index, "Feature scene order changed.")
        for field in ("head", "body", "speak", "art", "cite", "url", "note", "chapter", "sources", "original_url"):
            require(row.get(field) == expected.get(field), "Feature translation/source changed before splitting.")
    full_seconds = float(rows[-1]["start"] + rows[-1]["dur"])
    require(abs(full_seconds - float(split["source_seconds"])) < 0.000001
            and abs(full_seconds - float(full["seconds"])) < 0.000001, "Full-feature duration changed.")
    require(round(full_seconds * 24) == split["source_frames"], "Full-feature frame count changed.")
    require(abs(float(rows[30]["start"]) - BOUNDARY_SECONDS) < 0.000001, "Source chapter boundary changed.")
    source_cues = pkg.caption_rows(source / "captions.srt")
    require(source_cues == pkg.caption_rows(source / "captions.vtt") and len(source_cues) == 56,
            "Full-feature caption pair mismatch.")
    plans = split.get("plan", [])
    require(len(plans) == 2 and [x.get("part") for x in plans] == [1, 2], "Unexpected split plan.")
    additions = {}
    accepted = []
    for number in (1, 2):
        part = split["parts"][str(number)]
        plan = plans[number - 1]
        first, stop = (0, 30) if number == 1 else (30, 56)
        begin = 0.0 if number == 1 else BOUNDARY_SECONDS
        finish = BOUNDARY_SECONDS if number == 1 else full_seconds
        expected_seconds = finish - begin
        require(part.get("part") == number and part.get("key") == f"feature-part-{number}", "Wrong part identity.")
        for field in ("part", "key", "source_start_seconds", "source_end_seconds",
                      "source_start_frame", "source_end_frame", "seconds", "frames",
                      "source_scene_indices", "cue_count"):
            require(part.get(field) == plan.get(field), "Accepted part differs from the original split plan.")
        require(part["source_scene_indices"] == list(range(first, stop)) and part["cue_count"] == stop - first,
                "Part omits or repeats a source scene.")
        require(abs(part["source_start_seconds"] - begin) < 0.000001
                and abs(part["source_end_seconds"] - finish) < 0.000001
                and abs(part["seconds"] - expected_seconds) < 0.000001,
                "Part timing does not partition the full feature.")
        require(part["source_start_frame"] == round(begin * 24)
                and part["source_end_frame"] == round(finish * 24)
                and part["frames"] == round(expected_seconds * 24),
                "Part frame range changed.")
        require(3.1 < part["seconds"] <= 600, "Part duration is outside the accepted range.")
        require(part.get("full_decode_pass") is True and part.get("faststart") is True
                and part.get("editorial_content_changed") is False, "Part has not passed preservation/decode checks.")
        require(part.get("synthetic_narration") is True and part.get("language") == "es"
                and part.get("no_spend") is True, "Unexpected part narration provenance.")
        require((part.get("width"), part.get("height"), part.get("fps"),
                 part.get("video_codec"), part.get("audio_codec"), part.get("audio_hz"), part.get("channels"))
                == (1080, 1920, 24, "h264", "aac", 48000, 2), "Unexpected part media format.")
        for metric in ("decoded_peak_db", "decoded_rms_db"):
            require(isinstance(part.get(metric), (int, float)) and math.isfinite(part[metric]),
                    "Missing part audio measurement.")
        require(-60 < part["decoded_peak_db"] < -0.01 and part["decoded_rms_db"] > -60, "Part audio is silent or clipping.")
        require(abs(part.get("caption_offset_seconds", -1) - begin) < 0.000001,
                "Part caption offset does not match the source boundary.")
        require(set(part.get("files", {})) == {"mp4", "jpg", "srt", "vtt"}, "Part asset inventory is incomplete.")
        for ext, info in part["files"].items():
            name = f"feature-part-{number}.{ext}"
            relative = "es/media/" + name
            require(info.get("name") == name and info.get("repository_path") == relative,
                    "Unexpected split asset destination.")
            actual = pkg.file_info(receipt_path.parent / name, relative)
            require(actual["bytes"] == info["bytes"] and actual["sha256"] == info["sha256"],
                    "Split asset changed: " + name)
            additions[relative] = {"source": receipt_path.parent / name, **actual}
        with (receipt_path.parent / f"feature-part-{number}.jpg").open("rb") as image:
            require(image.read(3) == b"\xff\xd8\xff", "Part cover is not JPEG.")
        srt = pkg.caption_rows(receipt_path.parent / f"feature-part-{number}.srt")
        vtt = pkg.caption_rows(receipt_path.parent / f"feature-part-{number}.vtt")
        require(srt == vtt and len(srt) == part["cue_count"], "Part caption pair/count mismatch.")
        for shifted, original in zip(srt, source_cues[first:stop]):
            require(shifted[2] == original[2]
                    and abs(shifted[0] - (original[0] - begin)) <= 0.0011
                    and abs(shifted[1] - (original[1] - begin)) <= 0.0011,
                    "Part caption text or timestamp offset changed.")
        require(srt[0][0] >= 0 and srt[-1][1] <= expected_seconds + 0.001, "Part captions exceed its video.")
        accepted.append(part)
    require(sum(x["frames"] for x in accepted) == split["source_frames"]
            and sum(x["cue_count"] for x in accepted) == 56, "Combined parts do not preserve the feature.")
    pkg.assert_no_host_paths(receipt_bytes, "es/source/feature-parts.json")
    return source, receipt_path, receipt_bytes, split, accepted, rows, additions


def prepare_documents(pkg, originals, manifest, timing, rows, accepted):
    items = [{"film": film, "rows": film["scenes"], "seconds": timing[film["key"]]["seconds"]}
             for film in manifest["films"]]
    feature = next(f for f in manifest["films"] if f["key"] == "feature")
    expected_index = pkg.index_page(items)
    expected_feature = pkg.film_page({"film": feature, "rows": rows, "seconds": timing["feature"]["seconds"]})
    require(originals["es/README.md"] == expected_index, "Spanish index differs from the approved base template.")
    require(originals["es/films/feature.md"] == expected_feature, "Spanish feature page differs from the approved base template.")

    full_watch = pkg.link("Ver / descargar MP4", pkg.RAW + "es/media/feature.mp4")
    compact_watch = pkg.link("Completa", pkg.RAW + "es/media/feature.mp4")
    for part in accepted:
        number = part["part"]
        compact_watch += " · " + pkg.link(f"Parte {number}", pkg.RAW + f"es/media/feature-part-{number}.mp4")
    index = pkg.replace_once(expected_index, full_watch, compact_watch)
    lines = [
        "## Descargas en dos partes para TikTok", "",
        "Las dos partes conservan las 56 escenas de la película completa, en el mismo orden. "
        "El corte coincide con el inicio del capítulo 05, «Ocho gobernadores».", "",
        "| Parte | Duración | Escenas originales | Video | Subtítulos | Portada |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for part in accepted:
        n = part["part"]
        first, last = part["source_scene_indices"][0] + 1, part["source_scene_indices"][-1] + 1
        lines.append(f"| Parte {n} de 2 | {pkg.fmt(part['seconds'], duration=True)} | {first}–{last} | "
                     + pkg.link("Ver / descargar MP4", pkg.RAW + f"es/media/feature-part-{n}.mp4")
                     + " | " + pkg.link("SRT", f"../media/feature-part-{n}.srt")
                     + " · " + pkg.link("WebVTT", f"../media/feature-part-{n}.vtt")
                     + " | " + pkg.link("JPG", f"../media/feature-part-{n}.jpg") + " |")
    lines += [
        "", "**Tiempos de la transcripción:** los tiempos de abajo corresponden a la película completa. "
        "La parte 2 comienza en 5:47 (347 segundos) y su propio contador vuelve a cero. "
        "Para localizar una escena en la parte 2, resta 5:47 al tiempo indicado en la transcripción. "
        "Los subtítulos de cada parte ya tienen ese ajuste.", "",
        "[Correspondencia de escenas y verificación de las dos partes](../source/feature-parts.json)", "",
    ]
    addition = "\n".join(lines)
    feature_page = pkg.replace_once(expected_feature, "## Cómo leer las fuentes\n",
                                    addition + "\n## Cómo leer las fuentes\n")
    return {"es/README.md": index, "es/films/feature.md": feature_page}


def validate_links(repo, planned, documents, pkg):
    count = 0
    for relative, data in documents.items():
        text = data.decode("utf-8")
        urls = [a or b for a, b in re.findall(r"\]\((?:<([^>]+)>|([^\s)]+))\)", text)]
        urls += re.findall(r'(?:src|href)="([^"]+)"', text)
        for url in urls:
            if url.startswith(pkg.RAW):
                target = url[len(pkg.RAW):].split("#", 1)[0]
            elif url.startswith(("http://", "https://", "#")):
                continue
            else:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(relative), url.split("#", 1)[0]))
            pkg.safe_relative(target)
            require(target in planned or (repo / target).is_file(), f"Missing publication destination: {relative} -> {target}")
            count += 1
    return count


def build(args):
    root, repo = args.root.resolve(), args.repo.resolve()
    scripts = (args.scripts or Path(__file__).resolve().parent).resolve()
    pkg = load_package(scripts)
    originals, release, manifest, timing = validate_base(repo, pkg)
    preserved_totals = (release["film_count"], release["scene_count"], release["total_seconds"])
    source, split_path, split_bytes, split, accepted, rows, copies = validate_parts(root, repo, pkg, manifest, timing)
    updates = prepare_documents(pkg, originals, manifest, timing, rows, accepted)
    payloads = {"es/source/feature-parts.json": split_bytes}
    for name, expected in EXPECTED_TOOLS.items():
        path = scripts / name
        require(path.is_file() and not path.is_symlink() and digest(path) == expected,
                "Reviewed production tool changed or is missing: " + name)
        payloads["tools/" + name] = path.read_bytes()
    payloads["tools/add_spanish_parts.py"] = Path(__file__).resolve().read_bytes()
    for relative, data in {**payloads, **updates}.items():
        pkg.safe_relative(relative)
        require(0 < len(data) < pkg.MAX_FILE_BYTES, "Public text exceeds file size limit.")
        pkg.assert_no_host_paths(data, relative)
    new_names = set(payloads) | set(copies)
    require(len(new_names) == 13, "Unexpected post-package file count.")
    for relative in new_names:
        path = repo / relative
        require(not path.exists() and not path.is_symlink(), "Refusing existing additional file: " + relative)
    link_count = validate_links(repo, new_names, updates, pkg)

    entries = {e["path"]: dict(e) for e in release["files"]}
    for relative, data in updates.items():
        entries[relative] = {"path": relative, "bytes": len(data), "sha256": pkg.sha_bytes(data)}
    for relative, data in payloads.items():
        require(relative not in entries, "New tool/receipt already appears in release.")
        entries[relative] = {"path": relative, "bytes": len(data), "sha256": pkg.sha_bytes(data)}
    for relative, info in copies.items():
        require(relative not in entries, "New media already appears in release.")
        entries[relative] = {k: info[k] for k in ("path", "bytes", "sha256")}
    require(len(entries) == 61, "Expected 61 checksummed files plus release.json.")
    release["files"] = sorted(entries.values(), key=lambda e: e["path"])
    release["feature_distribution_parts"] = {
        "full_film": "es/media/feature.mp4",
        "receipt": "es/source/feature-parts.json",
        "receipt_sha256": pkg.sha_bytes(split_bytes),
        "source_video_sha256": split["source_files"]["short.mp4"],
        "source_seconds": split["source_seconds"], "source_scene_count": 56,
        "part_2_transcript_offset_seconds": BOUNDARY_SECONDS,
        "parts": [{
            "part": part["part"], "seconds": part["seconds"],
            "source_scene_range": [part["source_scene_indices"][0] + 1, part["source_scene_indices"][-1] + 1],
            "source_start_seconds": part["source_start_seconds"],
            "source_end_seconds": part["source_end_seconds"],
            "mp4": part["files"]["mp4"]["repository_path"],
            "cover": part["files"]["jpg"]["repository_path"],
            "srt": part["files"]["srt"]["repository_path"],
            "vtt": part["files"]["vtt"]["repository_path"],
        } for part in accepted],
        "counting_note": "Distribution parts repeat the complete feature; they are not additional films or unique scenes.",
    }
    release["production_tools"] = ["tools/render_spanish.py"] + sorted(k for k in payloads if k.startswith("tools/"))
    release["post_package_document_updates"] = [
        {"path": relative, "before_sha256": pkg.sha_bytes(originals[relative]), "after_sha256": pkg.sha_bytes(data)}
        for relative, data in sorted(updates.items())
    ]
    release["checks"].update({
        "feature_parts_complete_and_source_preserved": True,
        "feature_parts_caption_offsets_match": True,
        "feature_parts_receipts_and_hashes_match": True,
        "post_package_destination_links_resolve": True,
        "public_scripts_no_absolute_host_paths": True,
    })
    require((release["film_count"], release["scene_count"], release["total_seconds"]) == preserved_totals,
            "Adding distribution parts changed the unique series totals.")
    updates["es/source/release.json"] = pkg.json_bytes(release)
    pkg.assert_no_host_paths(updates["es/source/release.json"], "es/source/release.json")
    summary = {
        "status": "checked" if args.check_only else "added",
        "new_files": 13, "modified_files": sorted(updates), "new_public_files_total": 62,
        "films": release["film_count"], "scenes": release["scene_count"],
        "total_seconds": release["total_seconds"], "destination_links_checked": link_count,
        "parts": [{"part": p["part"], "seconds": p["seconds"], "scenes": p["cue_count"],
                   "video_sha256": p["files"]["mp4"]["sha256"]} for p in accepted],
        "split_receipt_sha256": pkg.sha_bytes(split_bytes),
        "release_sha256": pkg.sha_bytes(updates["es/source/release.json"]),
        "copied_tools": sorted(k for k in payloads if k.startswith("tools/")),
    }
    if args.check_only:
        return summary

    backups = (args.preimages or scripts / "parts-publication-preimages").resolve()
    require(not backups.exists() and not backups.is_symlink(), "Parts preimage directory already exists; inspect it before retrying.")
    require(not backups.is_relative_to(repo), "Preimages must remain outside the public repository.")
    require(backups.drive.casefold() == repo.drive.casefold(), "Preimages must be on the checkout's volume for atomic moves.")
    backups.mkdir(parents=True, exist_ok=False)
    for relative, data in originals.items():
        path = backups / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        require(digest(path) == pkg.sha_bytes(data), "Could not retain publication preimage: " + relative)
    (backups / "preimages.json").write_bytes(pkg.json_bytes({
        "schema": "one-more-day-spanish-parts-preimages/1",
        "retained_utc": datetime.now(timezone.utc).isoformat(),
        "documents": [{"path": name, "sha256": pkg.sha_bytes(data)} for name, data in originals.items()],
        "planned_new_files": sorted(new_names),
    }))
    stage = backups / "staged-publication"
    stage.mkdir()
    for relative, data in payloads.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        require(digest(target) == entries[relative]["sha256"], "Staged tool/receipt hash mismatch.")
    for relative, info in copies.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(info["source"], target)
        require(digest(target) == info["sha256"], "Staged part asset hash mismatch.")
    require(split_path.read_bytes() == split_bytes, "Split receipt changed during staging.")
    for name, expected in split["source_files"].items():
        require(digest(source / name) == expected, "Full-feature input changed during staging.")
    for relative, data in originals.items():
        require((repo / relative).read_bytes() == data, "Base publication changed during staging: " + relative)
    for relative in sorted(new_names):
        target = repo / relative
        require(not target.exists() and not target.is_symlink(), "Additional target appeared during staging.")
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage / relative, target)
    for relative, data in updates.items():
        require((repo / relative).read_bytes() == originals[relative], "Publication document changed during final write.")
        pkg.atomic_replace(repo / relative, data)
    for info in release["files"]:
        current = pkg.file_info(repo / info["path"], info["path"])
        require(current == info, "Final release file hash or size mismatch: " + info["path"])
    for relative, data in updates.items():
        require((repo / relative).read_bytes() == data, "Final publication document mismatch.")
    validate_links(repo, set(), {k: v for k, v in updates.items() if k.endswith(".md")}, pkg)
    (backups / "addition-summary.json").write_bytes(pkg.json_bytes(summary))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Existing production root")
    parser.add_argument("--repo", required=True, type=Path, help="Existing checkout containing the completed base package")
    parser.add_argument("--scripts", type=Path, help="Reviewed production scripts; default beside this script")
    parser.add_argument("--preimages", type=Path, help="New directory outside the checkout, on the same volume")
    parser.add_argument("--check-only", action="store_true", help="Validate without creating or changing files")
    args = parser.parse_args()
    try:
        result = build(args)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "refused", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

