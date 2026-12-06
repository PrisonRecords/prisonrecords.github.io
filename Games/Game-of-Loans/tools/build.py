"""Create a deterministic, self-contained player download using Python 3."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
from urllib.parse import urlparse
import re
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"
ART = ROOT / "art"
TOKENS = {
    "__OFFICIALS_PLATE_DATA__": "officials-final.webp",
    "__USSENATE_PLATE_DATA__": "ussenator.webp",
    "__SHERIFF_PLATE_DATA__": "sheriff.webp",
    "__PRESIDENT_PLATE_DATA__": "president.webp",
    "__COMMERCE_PLATE_DATA__": "commerce.webp",
    "__START_PLATE_DATA__": "start.webp",
    "__GARAGE_PLATE_DATA__": "garage.webp",
    "__GOV_PLATE_DATA__": "governor.webp",
    "__CHAMBER_PLATE_DATA__": "chamber.webp",
    "__MENU_PLATE_DATA__": "menu.webp",
    "__REFUSE_PLATE_DATA__": "refuse.webp",
    "__ACCEPT_PLATE_DATA__": "accept.webp",
    **{f"__NORA_{pose.upper()}_DATA__": f"nora-{pose}.webp"
       for pose in ("rest", "talk", "blink", "react")},
}

def load_offices():
    rules = json.loads((SOURCE / "office-rules.json").read_text(encoding="utf-8"))
    actions = json.loads((SOURCE / "office-actions.json").read_text(encoding="utf-8"))
    offices = rules["offices"]
    if set(actions) != {office["id"] for office in offices} or rules["version"] != 1:
        raise ValueError("Office IDs or level rule version do not match")
    unique = set()
    expected = 8
    for office in offices:
        office_id = office["id"]
        if office["start"] != expected or office["next"] <= expected:
            raise ValueError(f"Broken level threshold: {office_id}")
        expected = office["next"]
        if not actions[office_id]:
            raise ValueError(f"Office has no decisions: {office_id}")
        if not (ART / (office["art"] + ".webp")).is_file():
            raise ValueError(f"No office artwork for {office_id}")
        for card in actions[office_id]:
            if card["id"] in unique or not re.fullmatch(r"[a-z0-9-]+",card["id"]):
                raise ValueError(f"Duplicate or invalid action ID: {card['id']}")
            unique.add(card["id"])
            if not card["sources"] or not card["citation"] or not card["date"]:
                raise ValueError(f"Missing source or date for {card['id']}")
            for ref in card["sources"]:
                u = urlparse(ref["url"])
                if u.scheme != "https" or not u.hostname or not ref["label"]:
                    raise ValueError(f"Invalid source URL or label for {card['id']}")
            for lang in ("en","es"):
                for key in ("title","setup","prompt","actual","alternate","consequence","alternativeResult","receipt"):
                    if not isinstance(card[lang].get(key),str) or not card[lang][key].strip():
                        raise ValueError(f"Missing {lang} {key} for {card['id']}")
                if not 2 <= len(card[lang].get("facts",[])) <= 3:
                    raise ValueError(f"Supply two or three fact labels per language for {card['id']}")
    return {"__OFFICE_RULES_JSON__": rules, "__OFFICE_ACTIONS_JSON__": actions}

def compile_html(path, content_tables):
    content = path.read_text(encoding="utf-8")
    if "__OFFICE_EXHIBIT_JS__" in content:
        content = content.replace("__OFFICE_EXHIBIT_JS__", (SOURCE / "office-exhibits.js").read_text(encoding="utf-8"))
    for token, table in content_tables.items():
        content = content.replace(token, json.dumps(table, ensure_ascii=False, separators=(",",":")).replace("<", "\\u003c"))
    for token, asset in TOKENS.items():
        if token in content:
            encoded = base64.b64encode((ART / asset).read_bytes()).decode("ascii")
            content = content.replace(token, "data:image/webp;base64," + encoded)
    if re.search(r"__[A-Z][A-Z_]+_(?:DATA|JSON)__", content):
        raise ValueError(f"Unresolved image in {path}")
    return content.encode("utf-8")

def build(output, zip_path):
    output.mkdir(parents=True, exist_ok=True)
    files = {}
    content_tables = load_offices()
    for name in ("index.html", "harbor.html", "offices.html", "nora-booth.html", "stream.html",
                 "start-studio.py", "Start-Studio-Windows.cmd", "Play-Windows.cmd", "cut-take.py"):
        path = SOURCE / name
        files[name] = compile_html(path, content_tables) if name.endswith(".html") else path.read_bytes()
    for name in ("README.md", "CREATOR.md", "CAMPAIGN.md"):
        files[name] = (ROOT / name).read_bytes()
    for locale in ("en", "es"):
        name = f"checkpoints/auditor-{locale}.json"
        data = (SOURCE / name).read_bytes()
        checkpoint = json.loads(data)
        if (checkpoint["locale"], checkpoint["scene"], checkpoint["llcs"]) != (locale, "auditDesk", 2):
            raise ValueError(f"Invalid auditor review save: {name}")
        files[name] = data
    for name, data in files.items():
        (output / name).parent.mkdir(parents=True, exist_ok=True)
        (output / name).write_bytes(data)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w") as bundle:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, files[name], compresslevel=9)
    print(f"{zip_path.name}  sha256={hashlib.sha256(zip_path.read_bytes()).hexdigest()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--zip", type=Path, default=ROOT / "downloads" / "Game-of-Loans-Episode-01.zip")
    args = parser.parse_args()
    build(args.out, args.zip)
