"""Build the offline browser edition with Python 3.10+ and no dependencies.

Run from a source checkout: python tools/build_map.py [Legal-Map-Offline.zip]
Extract the complete ZIP before opening map.html in a modern browser.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from verify import Page, read_records, require, verify


CORE = {
    "map.html", "map.js", "portraits.js", "records.js", "index.html",
    "search.js", "films.html", "petition.html", "Petition.pdf", "Union.pdf",
    "cards.csv", "edges.csv", "ledger.csv", "florida.csv", "mark.png",
}
ASSETS = {".html", ".png", ".jpg", ".js", ".css", ".svg", ".csv", ".pdf",
          ".srt", ".vtt", ".mp4", ".webp", ".ico"}
INTRO = """ONE MORE DAY  /  OFFLINE MAP

Extract the entire ZIP. Keep the files together. Open map.html in a
modern browser with JavaScript enabled. No server or sign-in is needed.

map.html       Select a view or inspect a person, company or record.
index.html     Search the financial entries and connected records.
films.html     View transcripts, captions and source notes.
petition.html  Read the petition. Petition.pdf is the printable edition.
Union.pdf      Compare the monthly entries in Union Parish.
SHA256SUMS     Check the extracted files against their recorded hashes.

CSV downloads
Read ledger.csv with identifiers as text. The Florida welfare entries
in florida.csv also appear in ledger.csv. Count those rows only once.
The record types include checks, vouchers and invoices. Matching amounts
may describe one transaction. Connections in the map can describe
institutional or historical relationships as well as payments.

Internet access is required for external publishers, social media,
streaming and the latest release. To share a record with someone else,
use its link from the online edition. A local file address may reveal
personal folder names and will only work on your own device.

https://prisonrecords.github.io/map.html
https://github.com/PrisonRecords/prisonrecords.github.io
https://www.tiktok.com/@nomoreprisonforpr
"""


def collect(stage):
    """Copy only public map files and their declared local dependencies."""
    pending = CORE.copy()
    data = read_records(ROOT)
    for obj in data["cards"] + data["edges"] + data["ledger"]:
        for source in obj.get("sources", [obj]):
            if source.get("local"):
                pending.add(unquote(urlsplit(source["local"]).path))
    done = set()
    while pending:
        name = pending.pop()
        if name in done:
            continue
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", name), f"Review asset path {name}")
        path = ROOT / name
        require(path.suffix.lower() in ASSETS and path.is_file()
                and not path.is_symlink() and path.resolve().parent == ROOT,
                f"Missing or unsupported asset {name}")
        content = path.read_bytes()
        require(content, f"Empty file {name}")
        (stage / name).write_bytes(content)
        done.add(name)
        if name.endswith(".html"):
            page = Page(content.decode("utf-8-sig"))
            local = {unquote(urlsplit(ref).path) for ref in page.refs
                     if not urlsplit(ref).scheme and urlsplit(ref).path}
            if name == "map.html":
                require({"records.js", "portraits.js", "map.js"} <= local,
                        "Map scripts missing from the HTML")
            pending.update(p.removeprefix("./") for p in local)
    verify(stage)
    (stage / "00-START-HERE.txt").write_bytes(INTRO.encode())
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                   for p in sorted(stage.iterdir(), key=lambda p: p.name))
    (stage / "SHA256SUMS").write_bytes(sums.encode("ascii"))


def build(output):
    require(output.suffix.lower() == ".zip", "Output must end in .zip")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        stage = work / "site"
        stage.mkdir()
        collect(stage)
        archive = work / "archive.zip"
        files = sorted(stage.iterdir(), key=lambda p: p.name)
        with ZipFile(archive, "w") as z:
            for path in files:
                info = ZipInfo(path.name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(archive) as z:
            require(z.namelist() == [p.name for p in files], "ZIP entries differ")
            for path in files:
                require(z.read(path.name) == path.read_bytes(), f"Mismatch for {path.name}")
        require(archive.stat().st_size <= 150_000_000, "Archive exceeds 150 MB")
        os.replace(archive, output)
    print(f"{len(files)} files | {output.stat().st_size:,} bytes | {output.name}")
    print("SHA256", hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path("Legal-Map-Offline.zip"))
    try:
        build(parser.parse_args().output.absolute())
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"FAIL {exc}")
