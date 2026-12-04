"""Build the offline browser edition with Python 3.10+ and no dependencies.

Run from a source checkout: python tools/build_map.py [Legal-Map-Offline.zip]
Extract the complete ZIP before opening map.html in a modern browser.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from verify import Page, TABLES, check_path, check_table, read_records, require


ONLINE = "https://prisonrecords.github.io/"
CORE = {
    "map.html", "map.js", "portraits.js", "records.js", "records-search.html",
    "search.js", "Petition.pdf", "Union.pdf", "mark.png",
    "governor.html", "governor-es.html", "governor-data.json",
    "governor-rules.csv", "governor-income.csv",
    "cards.csv", "edges.csv", "ledger.csv", "florida.csv",
}
INTRO = """PRISONRECORDS  /  OFFLINE MAP  /  SECOND EDITION

Extract the entire ZIP. Keep the files together. Open map.html in a
modern browser with JavaScript enabled. No server or sign-in is needed.

map.html             Explore {cards:,} cards, {edges:,} connections and {routes} views.
records-search.html  Search the {ledger:,} financial entries and map cards.
governor.html        Read the Governor records and download the source data.
governor-es.html     Consultar los documentos del gobernador en español.
evidence*.pdf        Read selected pages from public records.
Petition.pdf         Read the printable petition.
Union.pdf            Compare the monthly entries in Union Parish.
SHA256SUMS           Check the extracted files against their recorded hashes.

CSV downloads
Read ledger.csv with identifiers as text. The Florida welfare entries
in florida.csv also appear in ledger.csv. Count those rows only once.
The record types include checks, vouchers and invoices. Matching amounts
may describe one transaction. Connections in the map can describe
institutional or historical relationships as well as payments.

Internet access is required for the series, home pages, external publishers,
social media and the latest release. To share a record with someone else,
use its link from the online edition. A local file address may reveal
personal folder names and will only work on your own device.

https://prisonrecords.github.io/map.html
https://github.com/PrisonRecords/prisonrecords.github.io
https://www.tiktok.com/@nomoreprisonforpr
"""


def offline_html(text, included):
    """Keep packaged links local. Only non-packaged navigation goes online."""
    def rewrite(match):
        ref = match["ref"]
        if ref.startswith(ONLINE) and urlsplit(ref).path.removeprefix("/") in included:
            ref = ref[len(ONLINE):]
        parts = urlsplit(ref)
        if parts.scheme or not parts.path:
            return match[0]
        path = unquote(parts.path)
        require(not parts.netloc and "\\" not in path and ".." not in path.split("/")
                and not path.startswith("//"), f"Unsafe navigation target {ref}")
        file = path.removeprefix("./").removeprefix("/")
        if file in included:
            dest = ref.removeprefix("./").removeprefix("/")
        else:
            dest = ONLINE + ref.removeprefix("./").removeprefix("/")
        return match["start"] + dest + match["quote"]

    return re.sub(r"""(?P<start><a\b[^>]*?\shref\s*=\s*(?P<quote>["']))(?P<ref>[^"']*)(?P=quote)""",
                  rewrite, text, flags=re.I)


def validate(stage):
    """Run the shared table and path checks without requiring the online film archive."""
    data = read_records(stage)
    ids = {key: check_table(stage, key, data[key]) for key in TABLES}
    for edge in data["edges"]:
        require({edge["from"], edge["to"]} <= ids["cards"], f"Missing endpoint on {edge['id']}")
    for name, route in data["routes"].items():
        require(set(route["points"]) <= ids["cards"] and set(route["links"]) <= ids["edges"],
                f"Dangling reference in view {name}")
    pages = {p: Page(p.read_text(encoding="utf-8-sig")) for p in stage.glob("*.html")}
    for file, page in pages.items():
        for ref in set(page.refs):
            link = urlsplit(ref)
            if link.path == "map.html" and link.fragment.startswith("view="):
                view = parse_qs(link.fragment).get("view", [""])[0]
                require(view in data["routes"], f"Unknown map view {view}")
                ref = link.path
            check_path(stage, pages, file, ref)
    for name, scripts in (("map.html", {"records.js", "portraits.js", "map.js"}),
                          ("records-search.html", {"records.js", "search.js"})):
        refs = {urlsplit(ref).path.removeprefix("./") for ref in pages[stage / name].refs}
        require(scripts <= refs, f"Missing scripts on {name}")
    for key in TABLES:
        labels = [label for url, label in pages[stage / "records-search.html"].anchors
                  if urlsplit(url).path == key + ".csv"]
        require(labels and all(re.findall(r"\d+(?:,\d{3})*", s.replace(",", "")) ==
                               [str(len(ids[key]))] for s in labels), f"Incorrect {key} count")
    for obj in data["cards"] + data["edges"] + data["ledger"]:
        for source in obj.get("sources", [obj]):
            require(source.get("url") or source.get("local"), f"Blank source on {obj['id']}")
            if source.get("url"):
                u = urlsplit(source["url"])
                require(u.scheme == "https" and u.hostname and not u.username,
                        f"Invalid public URL on {obj['id']}")
            if source.get("local"):
                check_path(stage, pages, stage / "map.html", source["local"])
    gov = json.loads((stage / "governor-data.json").read_text(encoding="utf-8-sig"))
    require(gov.get("income") and gov.get("rules"), "Missing Governor data")
    counts = {k: len(data[k]) for k in (*TABLES, "routes")}
    print("PASS", ", ".join(f"{n:,} {k}" for k, n in counts.items()))
    return counts


def collect(stage):
    """Use an explicit allowlist so landing pages cannot pull videos into the ZIP."""
    names = CORE.copy()
    data = read_records(ROOT)
    for obj in data["cards"] + data["edges"] + data["ledger"]:
        for source in obj.get("sources", [obj]):
            if source.get("local"):
                parts = urlsplit(source["local"])
                name = unquote(parts.path)
                require(not parts.scheme and not parts.netloc and
                        re.fullmatch(r"evidence[0-9]+\.pdf", name), f"Review local excerpt {name}")
                names.add(name)
    for name in sorted(names):
        path = ROOT / name
        require(path.is_file() and not path.is_symlink() and path.resolve().parent == ROOT,
                f"Missing or unsafe asset {name}")
        content = path.read_bytes()
        require(content, f"Empty file {name}")
        if name.endswith(".html"):
            content = offline_html(content.decode("utf-8-sig"), names).encode()
        elif name == "search.js":
            # Preserve local record navigation while copying only public URLs.
            hook = b"async function copy(u,b){"
            require(content.count(hook) == 1, "Review changed search sharing code")
            content = content.replace(hook, hook + (
                "\n u='" + ONLINE + "records-search.html'+new URL(u).hash;\n").encode())
        (stage / name).write_bytes(content)
    counts = validate(stage.resolve())
    (stage / "00-START-HERE.txt").write_bytes(INTRO.format(**counts).encode())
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
