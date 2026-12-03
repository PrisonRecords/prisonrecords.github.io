"""Package the reviewed Spanish series into the existing GitHub archive.

Standard-library only. No network calls, git commands, publication, or HTML builds.
Run --check-only first. Existing Spanish output and changed English documents
cause a refusal. Recoverable document preimages remain outside the repository.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from html import escape
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile

SCHEMA = "one-more-day-spanish/1"
COUNTS = {
    "feature": 56, "money-fee": 5, "union-quarter": 7,
    "money-quick": 5, "money": 23, "ethics-quick": 6,
    "ethics": 18, "history-quick": 5, "history": 21,
}
SHORTS = ["money-fee", "union-quarter", "money-quick", "ethics-quick", "history-quick"]
SOURCE_DEPENDENCIES = {
    "video/explain/build.py", "video/explain/render.py", "video/explain/icons.py",
    "video/shorts/base.py", "video/shorts/render.py",
}
CHANNEL = "https://www.tiktok.com/@nomoreprisonforpr"
RAW = "https://raw.githubusercontent.com/PrisonRecords/prisonrecords.github.io/main/"
PETITION = "https://github.com/PrisonRecords/prisonrecords.github.io/blob/main/Petition.pdf"
UNION_TIKTOK = CHANNEL + "/video/7714926800089943317"
MAX_FILE_BYTES = 95_000_000
EXPECTED_DOCS = {
    "README.md": "a5abe8fa51d48cd14c2675128a33eb881d4331b39f3348154c97a08afb925c20",
    "films/README.md": "f28bf003277b7a934ac348760bfd94cd119b574680fadd9e8ab1f595e68c1af0",
    "films/union-quarter.md": "a3ec259886c5209116779d3c007e2b8cf41910d9210cfc4cb9e9c7d23b4bf61f",
    "films/money-fee.md": "e0e64d71a6faa33970912b487f79b5d9760601892031283af68b1875e1e8d241",
    "films/feature.md": "66ba6d011a0bcb83e67f46502ed70de0099d0b79d08a833040ac082d54da5805",
    "films/money.md": "4b14d52440833ddf5207a93da95639f5b7f49eceb653474a5bf31bf300016a3a",
    "films/money-quick.md": "b67e3aab5c33ce16807664254474fcc466a7518505e8fc85bf6286ec448f726f",
    "films/ethics.md": "96d6b1199216d4f37d96007524d83ccdee7c56921478f2beb26be1361bd17b52",
    "films/ethics-quick.md": "3b1a115c8999252d1496e6e8aa1835c057f171e42b8a1aa8662287d028503cb9",
    "films/history.md": "328061b8e2ac1883511e12457c4422b186bf3c2109dc70223f0fac5a5a5cf995",
    "films/history-quick.md": "d8c591ec045d8555916e9e3c657a064cae2e3b13cbafcbb1a8680dd03a7d2756",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def json_bytes(value) -> bytes:
    # Same serialization as the production renderer's film_digest.
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def read_json(path: Path):
    return json.loads(path.read_text("utf-8-sig"))


def safe_relative(value: str) -> str:
    p = PurePosixPath(value)
    require(value == p.as_posix() and not p.is_absolute()
            and ".." not in p.parts and "\\" not in value and ":" not in value,
            "Unsafe relative artifact path.")
    return value


def file_info(path: Path, relative: str) -> dict:
    require(path.is_file() and not path.is_symlink(), "Missing or linked input: " + relative)
    size = path.stat().st_size
    require(0 < size < MAX_FILE_BYTES, "File is empty or exceeds the 95 MB publication limit: " + relative)
    return {"path": safe_relative(relative), "bytes": size, "sha256": digest(path)}


def fmt(seconds: float, *, duration: bool = False) -> str:
    # Durations round to the nearest second; scene starts round down.
    total = int(math.floor(seconds + (0.5 if duration else 0)))
    minutes, sec = divmod(total, 60)
    return f"{minutes}:{sec:02d}"


def md(text: str) -> str:
    return str(text).replace("~", " ").replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]").replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def link(label: str, url: str) -> str:
    require("\n" not in url and ">" not in url and "<" not in url, "Unsafe source URL.")
    return f"[{md(label)}](<{url}>)"


def linked_note(note: str) -> str:
    parts = re.split(r"(https?://[^\s]+)", note)
    return "".join(link("Fuente adicional", x) if x.startswith(("https://", "http://")) else md(x) for x in parts)


def get_stamp(text: str) -> float:
    h, m, tail = text.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(tail)


def caption_rows(path: Path) -> list[tuple[float, float, str]]:
    text = path.read_text("utf-8-sig").replace("\r\n", "\n")
    cues = []
    pattern = re.compile(r"^(\d{2}:\d{2}:\d{2}[,.]\d{3}) --> (\d{2}:\d{2}:\d{2}[,.]\d{3})(?:[ \t].*)?$")
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        lines = block.splitlines()
        matching = [(i, pattern.fullmatch(line)) for i, line in enumerate(lines) if "-->" in line]
        for i, match in matching:
            require(match is not None, "Malformed caption timing: " + path.name)
            cues.append((get_stamp(match.group(1)), get_stamp(match.group(2)), " ".join(" ".join(lines[i + 1:]).split())))
    require(cues, "No caption cues: " + path.name)
    return cues


def inspect_film(root: Path, film: dict, cache: dict) -> dict:
    key = film["key"]
    source_dir = "money-union-quarter" if key == "union-quarter" else key
    require(film.get("source_dir") == source_dir, "Unexpected English source directory: " + key)
    source_path = root / "video/explain" / source_dir / "timed.json"
    require(digest(source_path) == film["source_sha256"], "English source hash changed: " + key)
    original = read_json(source_path)
    proposed = film["scenes"]
    require(len(original) == len(proposed) == COUNTS[key], "Scene count changed: " + key)
    out = root / "video/explain" / ("es-" + key)
    rows = read_json(out / "timed.json")
    receipt = read_json(out / "render_receipt.json")
    require(len(rows) == COUNTS[key], "Spanish scene count changed: " + key)
    require(receipt.get("schema") == SCHEMA and receipt.get("film") == key, "Wrong render receipt: " + key)
    require(receipt.get("manifest_film_sha256") == sha_bytes(json_bytes(film)), "Rendered translation is stale: " + key)
    require(receipt.get("english_source_sha256") == film["source_sha256"], "Render source mismatch: " + key)
    require(receipt.get("scenes") == len(rows), "Render receipt scene count mismatch: " + key)
    require(receipt.get("language") == "es" and receipt.get("synthetic_narration") is True, "Narration metadata mismatch: " + key)
    require(receipt.get("voice") == "ef_dora" and receipt.get("no_spend") is True, "Unexpected narration provenance: " + key)
    require((receipt.get("width"), receipt.get("height"), receipt.get("fps"), receipt.get("video_codec"), receipt.get("audio_codec")) == (1080, 1920, 24, "h264", "aac"), "Unexpected video format: " + key)
    require(receipt.get("audio_hz") == 48000 and receipt.get("channels") == 2, "Unexpected audio format: " + key)
    require(receipt.get("full_decode_pass") is True and receipt.get("faststart") is True, "Video verification has not passed: " + key)
    require(isinstance(receipt.get("decoded_peak_db"), (int, float)) and receipt["decoded_peak_db"] < -0.01, "Decoded audio clipping result missing: " + key)
    dependencies = receipt.get("source_dependency_hashes", {})
    require(set(dependencies) == SOURCE_DEPENDENCIES, "Unexpected renderer source dependency list: " + key)
    for relative, expected in dependencies.items():
        if relative not in cache:
            cache[relative] = digest(root / relative)
        require(cache[relative] == expected, "Production renderer source changed: " + relative)

    end = 0.0
    for i, (old, entry, row) in enumerate(zip(original, proposed, rows)):
        require(entry.get("index") == row.get("index") == i, f"Scene order changed: {key}/{i}")
        repaired = entry.get("original_url") == old["url"] and "dropbin.net" in old["url"] and entry["url"] == PETITION
        require(entry["url"] == old["url"] or repaired, f"Source URL changed: {key}/{i}")
        for field in ("head", "body", "speak", "art", "cite", "url", "note", "chapter", "original_url", "sources"):
            require(row.get(field) == entry.get(field), f"Rendered text/source changed: {key}/{i}/{field}")
        for field in ("head", "body", "cite", "url"):
            require(isinstance(row.get(field), str) and row[field].strip(), f"Missing text/source: {key}/{i}/{field}")
        require(row["url"].startswith(("https://", "http://")), f"Non-public source URL: {key}/{i}")
        start, duration = float(row["start"]), float(row["dur"])
        require(math.isfinite(start) and math.isfinite(duration) and duration > 0 and abs(start - end) < 0.001,
                f"Non-contiguous or invalid timing: {key}/{i}")
        require(float(row.get("narration_seconds", 0)) > 0, f"Missing narration timing: {key}/{i}")
        end = start + duration

    require(abs(end - float(receipt["seconds"])) < 0.05, "Duration mismatch: " + key)
    files = {}
    for source_name, extension in [("short.mp4", "mp4"), ("Cover.jpg", "jpg"), ("captions.srt", "srt"), ("captions.vtt", "vtt")]:
        info = file_info(out / source_name, f"es/media/{key}.{extension}")
        files[extension] = {"source": out / source_name, **info}
    require(files["mp4"]["sha256"] == receipt["video_sha256"] and files["mp4"]["bytes"] == receipt["bytes"], "Video bytes differ from the verified render: " + key)
    for ext in ("srt", "vtt"):
        require(files[ext]["sha256"] == receipt[ext + "_sha256"], "Captions differ from the verified render: " + key)
    with (out / "Cover.jpg").open("rb") as image:
        require(image.read(3) == b"\xff\xd8\xff", "Cover is not a JPEG: " + key)
    require((out / "Narration.txt").is_file(), "Missing completed narration transcript: " + key)
    srt, vtt = caption_rows(out / "captions.srt"), caption_rows(out / "captions.vtt")
    require(srt == vtt and len(srt) == receipt.get("caption_cues") == len(rows), "Caption cue mismatch: " + key)
    previous_end = 0.0
    for i, ((start, stop, caption), row) in enumerate(zip(srt, rows)):
        expected_text = " ".join((row.get("speak") or row["body"]).replace("~", " ").split())
        expected_end = row["start"] + 0.18 + row["narration_seconds"]
        require(caption == expected_text, f"Caption text mismatch: {key}/{i}")
        require(start >= previous_end - 0.001 and stop > start and stop <= row["start"] + row["dur"] + 0.001,
                f"Caption outside scene: {key}/{i}")
        require(abs(start - (row["start"] + 0.18)) <= 0.0011 and abs(stop - expected_end) <= 0.0011,
                f"Caption/narration timing mismatch: {key}/{i}")
        previous_end = stop
    require(abs(previous_end - float(receipt["last_caption_end"])) <= 0.0011, "Last caption timing mismatch: " + key)
    return {"film": film, "rows": rows, "seconds": end, "files": files,
            "timed_sha256": digest(out / "timed.json"), "render_receipt_sha256": digest(out / "render_receipt.json")}


def film_page(item: dict) -> bytes:
    film, rows = item["film"], item["rows"]
    key, title = film["key"], film["title"]
    lines = [
        "# " + md(title), "",
        "[Serie en español](../README.md) · " + link("English version", f"../../films/{key}.md") +
        " · [Archivo principal](../../README.md) · " + link("Canal de TikTok", CHANNEL), "",
        f"**Duración:** {fmt(item['seconds'], duration=True)} · **Idioma:** español · **Narración:** sintética (IA).", "",
        md(film["description"]), "",
        link("Ver o descargar el video MP4", RAW + f"es/media/{key}.mp4"), "",
        link("Subtítulos SRT", f"../media/{key}.srt") + " · " + link("Subtítulos WebVTT", f"../media/{key}.vtt") +
        " · " + link("Portada", f"../media/{key}.jpg"), "",
        f'<a href="{escape(RAW + f"es/media/{key}.mp4", quote=True)}"><img src="../media/{key}.jpg" width="216" alt="{escape(title, quote=True)}"></a>', "",
        "## Cómo leer las fuentes", "",
        "Edición en español de la misma investigación documental. Los documentos originales conservan su idioma, "
        "principalmente inglés; las explicaciones y notas son traducciones editoriales, no traducciones oficiales. "
        "La narración utiliza Kokoro, voz ef_dora. Los subtítulos siguen cada escena narrada y no están sincronizados palabra por palabra.", "",
        "Los importes están expresados en dólares estadounidenses. Se conservan la coma de miles y el punto decimal de los registros. "
        "Una autorización, una aportación de campaña o una relación empresarial no demuestra por sí sola un pago realizado, "
        "un ingreso personal ni una infracción. Las propuestas de reforma se identifican por separado.", "",
    ]
    if key == "money-fee":
        lines += ["La resolución de Barahona del 31 de marzo de 2025 trata de jurisdicción sobre las partes. "
                  "Describe una relación de servicios contables, pero no determina la responsabilidad por los hechos denunciados "
                  "ni cuantifica la tarifa o las distribuciones a los socios. Los socios nombrados son entidades, no pagos personales.", ""]
    if key == "union-quarter":
        lines += ["Las actas de agosto de 2026 autorizan una transferencia equivalente al 25% de la factura contable. "
                  "Los veinte participantes son un ejemplo hipotético. Las actas no verifican una factura, un pago, "
                  "una deducción salarial ni la ejecución de la transferencia.", ""]
    lines += ["## Transcripción y fuentes por escena", ""]
    for row in rows:
        lines += [f"### {fmt(row['start'])} · {md(row['head'])}", ""]
        if row.get("chapter"):
            lines += ["**Capítulo:** " + md(row["chapter"]), ""]
        lines += [md(row.get("speak") or row["body"]), "", link(row["cite"], row["url"]), ""]
        if row.get("note"):
            lines += [linked_note(row["note"]), ""]
        known = {row["url"], *re.findall(r"https?://[^\s]+", row.get("note", ""))}
        for url in row.get("sources", []):
            if isinstance(url, str) and url.startswith(("http://", "https://")) and url not in known:
                lines += [link("Fuente adicional", url), ""]
                known.add(url)
    lines += ["[Volver a la serie en español](../README.md) · " + link("Consultar la versión en inglés", f"../../films/{key}.md"), ""]
    return "\n".join(lines).encode("utf-8")


def index_page(items: list[dict]) -> bytes:
    by_key = {x["film"]["key"]: x for x in items}
    lines = [
        "# Un día más · Serie en español", "",
        "[English archive](../README.md) · [Películas en inglés](../films/README.md) · " +
        link("Canal de TikTok", CHANNEL) + " · [Documentos por estado](../records/README.md)", "",
        "**Las nueve películas, ahora con narración, texto en pantalla y subtítulos en español.** "
        "Sigue el dinero, abre los documentos y revisa lo que cada registro demuestra. Los videos y sus fuentes forman parte de este mismo archivo de GitHub.", "",
        "## Ver la serie", "",
        "| Película | Duración | Video | Transcripción y fuentes |",
        "| --- | --- | --- | --- |",
    ]
    for item in items:
        film = item["film"]
        key = film["key"]
        lines.append("| " + md(film["title"]) + " | " + fmt(item["seconds"], duration=True) + " | " +
                     link("Ver / descargar MP4", RAW + f"es/media/{key}.mp4") + " | " +
                     link(str(len(item["rows"])) + " escenas", f"films/{key}.md") + " |")
    lines += ["", "## Cortos para empezar", "", "Selecciona una portada para ver el video, los subtítulos y sus fuentes.", ""]
    for key in SHORTS:
        title = by_key[key]["film"]["title"]
        lines.append(f'<a href="films/{key}.md"><img src="media/{key}.jpg" width="135" alt="{escape(title, quote=True)}"></a>')
    lines += [
        "", "## Documentos, traducción y alcance", "",
        "Serie documental basada en registros públicos, con fines informativos y educativos. "
        "Las explicaciones, rótulos y notas están traducidos al español. Los documentos originales conservan su idioma, principalmente inglés. "
        "La traducción editorial no sustituye al documento ni constituye una traducción oficial.", "",
        "La narración es sintética: Kokoro, voz ef_dora. Los tiempos se ajustaron a la narración en español. "
        "Los subtítulos SRT y WebVTT siguen las escenas narradas; no están sincronizados palabra por palabra. "
        "Cada película conserva su enlace a la edición en inglés.", "",
        "Todos los importes están expresados en dólares estadounidenses. Las cifras conservan la coma de miles y el punto decimal de los registros. "
        "No deben sumarse filas que representen el mismo movimiento mediante comprobantes, cheques o ajustes distintos.", "",
        "Una autorización no prueba que una transferencia se haya ejecutado. Una aportación de campaña no equivale a un ingreso personal. "
        "Una relación empresarial no demuestra por sí sola una infracción. Los ejemplos, las inferencias, los datos no verificados "
        "y las propuestas de reforma se señalan en las notas de cada escena.", "",
        "## Seguir investigando", "",
        "[Fuentes originales y documentos](../records/evidence.md) · [Organizaciones y centros](../records/organizations.md) · "
        "[Datos financieros](../ledger.csv) · [Petición y propuestas](../Petition.pdf)", "",
        "[Guion y fuentes de la edición en español](source/series.json) · "
        "[Archivos, duraciones y huellas SHA-256](source/release.json) · "
        "[Herramienta de producción](../tools/render_spanish.py)", "",
    ]
    return "\n".join(lines).encode("utf-8")


def insert_language_link(data: bytes, line: str) -> bytes:
    require(b"<!-- spanish-editions -->" not in data, "Spanish navigation already exists.")
    end = data.find(b"\n")
    require(end >= 0 and data.startswith(b"# "), "Unexpected Markdown heading.")
    newline = b"\r\n" if data[:end].endswith(b"\r") else b"\n"
    inserted = newline + b"<!-- spanish-editions -->" + newline + line.encode("utf-8") + newline + b"<!-- /spanish-editions -->" + newline
    return data[:end + 1] + inserted + data[end + 1:]


def replace_once(data: bytes, old: str, new: str) -> bytes:
    old_bytes = old.encode("utf-8")
    require(data.count(old_bytes) == 1, "Expected single English watch link not found.")
    return data.replace(old_bytes, new.encode("utf-8"), 1)


def update_documents(repo: Path) -> tuple[dict[str, bytes], dict[str, bytes]]:
    originals, updates = {}, {}
    for relative, expected in EXPECTED_DOCS.items():
        path = repo / relative
        require(path.is_file() and not path.is_symlink(), "Missing English document: " + relative)
        data = path.read_bytes()
        require(sha_bytes(data) == expected, "English document changed; re-review before packaging: " + relative)
        originals[relative] = data
        if relative == "README.md":
            navigation = "**Español:** [Las nueve películas, con narración y subtítulos en español](es/README.md)."
        elif relative == "films/README.md":
            navigation = "**Español:** [Ver las nueve películas en español](../es/README.md)."
        else:
            key = Path(relative).stem
            navigation = "**Español:** " + link("Ver esta película, su transcripción y sus fuentes en español", f"../es/films/{key}.md") + "."
        updates[relative] = insert_language_link(data, navigation)

    old = RAW + "union-quarter.mp4"
    updates["README.md"] = replace_once(
        updates["README.md"],
        "| Union Parish: 25% accounting authorization | [Original MP4](" + old + ")",
        "| Union Parish: 25% accounting authorization | [TikTok](" + UNION_TIKTOK + ")",
    )
    updates["films/README.md"] = replace_once(
        updates["films/README.md"], "[Original MP4](<" + old + ">)", "[TikTok](<" + UNION_TIKTOK + ">)",
    )
    updates["films/union-quarter.md"] = replace_once(
        updates["films/union-quarter.md"],
        "[Original MP4](<" + old + ">)",
        "[Watch on TikTok](<" + UNION_TIKTOK + ">) · [Original MP4](<" + old + ">)",
    )
    return originals, updates


def atomic_replace(path: Path, data: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".writing", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def assert_no_host_paths(data: bytes, label: str) -> None:
    text = data.decode("utf-8")
    require(not re.search(r"(?i)\b[A-Z]:[\\/]|/(?:Users|home|workspace)/", text), "Host-local path in public text: " + label)


def build(args) -> dict:
    root, manifest_path, repo = args.root.resolve(), args.manifest.resolve(), args.repo.resolve()
    require(root.is_dir() and repo.is_dir(), "Existing production root and repository are required.")
    require((repo / ".git").exists(), "Destination is not the existing checkout.")
    require(not (repo / "es").exists(), "Refusing existing es/ output.")
    require(not (repo / "tools/render_spanish.py").exists(), "Refusing existing tools/render_spanish.py.")
    runner = (args.runner or manifest_path.parent / "render_spanish.py").resolve()
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8-sig"))
    require(manifest.get("schema") == SCHEMA and manifest.get("language") == "es", "Wrong manifest schema/language.")
    films = manifest.get("films", [])
    require(len(films) == 9 and {f["key"] for f in films} == set(COUNTS), "Expected the complete nine-film series.")
    require(sum(len(f["scenes"]) for f in films) == 146, "Expected 146 source-linked scenes.")
    require(manifest.get("original_commit") == "aeadb9139e58749c427dd107541a26220200d125", "Unexpected source archive revision.")
    require(manifest.get("voice") == {"name": "ef_dora", "language": "es", "speed": 1.03}, "Unexpected voice settings.")
    assert_no_host_paths(manifest_bytes, "es/source/series.json")
    runner_bytes = runner.read_bytes()
    assert_no_host_paths(runner_bytes, "tools/render_spanish.py")
    originals, updates = update_documents(repo)

    cache = {}
    items = [inspect_film(root, film, cache) for film in films]
    payloads = {"es/README.md": index_page(items), "es/source/series.json": manifest_bytes,
                "tools/render_spanish.py": runner_bytes}
    for item in items:
        payloads[f"es/films/{item['film']['key']}.md"] = film_page(item)
    copies = {info["path"]: info for item in items for info in item["files"].values()}
    for relative, payload in payloads.items():
        safe_relative(relative)
        require(0 < len(payload) < MAX_FILE_BYTES, "Public text exceeds size limit: " + relative)
        assert_no_host_paths(payload, relative)
    new_info = [{"path": k, "bytes": len(v), "sha256": sha_bytes(v)} for k, v in payloads.items()]
    new_info += [{k: info[k] for k in ("path", "bytes", "sha256")} for info in copies.values()]
    changed = [{"path": k, "before_sha256": sha_bytes(originals[k]), "after_sha256": sha_bytes(v)} for k, v in updates.items()]
    release = {
        "schema": "one-more-day-spanish-publication/1", "language": "es",
        "series_title": manifest["series_title"], "original_commit": manifest["original_commit"],
        "series_manifest_sha256": sha_bytes(manifest_bytes), "renderer_sha256": sha_bytes(runner_bytes),
        "film_count": 9, "scene_count": 146, "synthetic_narration": True,
        "voice": manifest["voice"], "no_spend": True,
        "total_seconds": round(sum(x["seconds"] for x in items), 3),
        "films": [{"key": x["film"]["key"], "title": x["film"]["title"], "seconds": x["seconds"],
                   "scenes": len(x["rows"]), "english_source_sha256": x["film"]["source_sha256"],
                   "timed_json_sha256": x["timed_sha256"], "render_receipt_sha256": x["render_receipt_sha256"],
                   "mp4": x["files"]["mp4"]["path"]} for x in items],
        "files": sorted(new_info, key=lambda x: x["path"]),
        "updated_documents": sorted(changed, key=lambda x: x["path"]),
        "checks": {"original_sources_match": True, "rendered_manifest_matches": True,
                   "source_urls_preserved_or_exact_petition_repair": True,
                   "video_receipts_and_asset_hashes_match": True, "full_decode_pass": True,
                   "caption_text_and_timing_match": True, "every_file_under_95_mb": True},
        "checksum_scope": "The files list covers new publication files except this self-referential release.json.",
    }
    payloads["es/source/release.json"] = json_bytes(release)
    assert_no_host_paths(payloads["es/source/release.json"], "es/source/release.json")
    planned = set(payloads) | set(copies)
    require(len(planned) == 49, "Unexpected publication file count.")
    for relative in planned:
        require(not (repo / relative).exists(), "Refusing existing planned file: " + relative)
    summary = {
        "status": "checked" if args.check_only else "packaged",
        "new_files": len(planned), "modified_files": sorted(updates),
        "films": 9, "scenes": 146, "total_seconds": release["total_seconds"],
        "total_video_bytes": sum(x["files"]["mp4"]["bytes"] for x in items),
        "manifest_sha256": sha_bytes(manifest_bytes), "renderer_sha256": sha_bytes(runner_bytes),
        "release_sha256": sha_bytes(payloads["es/source/release.json"]),
        "runtimes": {x["film"]["key"]: fmt(x["seconds"], duration=True) for x in items},
    }
    if args.check_only:
        return summary

    backups = (args.preimages or manifest_path.parent / "publication-preimages").resolve()
    require(not backups.exists(), "Preimage directory already exists; inspect it before any rerun.")
    require(not backups.is_relative_to(repo), "Preimages must be outside the public repository.")
    backups.mkdir(parents=True, exist_ok=False)
    for relative, data in originals.items():
        target = backups / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        require(digest(target) == sha_bytes(data), "Failed to retain document preimage: " + relative)
    (backups / "preimages.json").write_bytes(json_bytes({
        "schema": "one-more-day-spanish-publication-preimages/1",
        "retained_utc": datetime.now(timezone.utc).isoformat(),
        "documents": [{"path": k, "sha256": sha_bytes(v)} for k, v in originals.items()],
        "planned_new_files": sorted(planned),
    }))
    stage = backups / "staged-publication"
    stage.mkdir()
    for relative, payload in payloads.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    for relative, info in copies.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(info["source"], target)
        require(digest(target) == info["sha256"], "Copy verification failed: " + relative)
    # Check all preimages again immediately before changing the checkout.
    for relative, data in originals.items():
        require((repo / relative).read_bytes() == data, "Document changed during packaging: " + relative)
    require(not (repo / "es").exists() and not (repo / "tools/render_spanish.py").exists(), "Output appeared during packaging.")
    (repo / "tools").mkdir(exist_ok=True)
    os.replace(stage / "es", repo / "es")
    os.replace(stage / "tools/render_spanish.py", repo / "tools/render_spanish.py")
    for relative, data in updates.items():
        require((repo / relative).read_bytes() == originals[relative], "Document changed during final write: " + relative)
        atomic_replace(repo / relative, data)
    for info in release["files"]:
        require(digest(repo / info["path"]) == info["sha256"], "Installed file verification failed: " + info["path"])
    for relative, data in updates.items():
        require((repo / relative).read_bytes() == data, "Installed document mismatch: " + relative)
    require(digest(repo / "es/source/release.json") == summary["release_sha256"], "Installed release receipt mismatch.")
    (backups / "packaging-summary.json").write_bytes(json_bytes(summary))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Existing PRISON_FOR_MONEY production root")
    parser.add_argument("--manifest", required=True, type=Path, help="Reviewed production series.json")
    parser.add_argument("--repo", required=True, type=Path, help="Existing prison-records checkout")
    parser.add_argument("--runner", type=Path, help="Default: render_spanish.py beside the manifest")
    parser.add_argument("--preimages", type=Path, help="New backup directory outside the checkout")
    parser.add_argument("--check-only", action="store_true", help="Validate and report without creating or changing files")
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

