"""Read-only preflight. Run python verify.py [site-directory] before publishing."""
import csv
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

WELFARE = "70-20-2-623001"
TABLES = ("cards", "edges", "ledger", "florida")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_records(root):
    # Parse the payload as JSON. Never evaluate site code.
    source = (root / "records.js").read_text(encoding="utf-8-sig").strip()
    start = re.match(r"window\.RECORDS\s*=\s*", source)
    require(start, "Unexpected records.js header")
    data, end = json.JSONDecoder().raw_decode(source, start.end())
    tail = source[end:].strip()
    expected = (';\nwindow.RECORDS.florida=window.RECORDS.ledger.filter('
                'r=>r.account.startsWith("' + WELFARE + '"));')
    require(tail == expected, "Florida filter changed. Review records.js.")
    data["florida"] = [r for r in data["ledger"] if r["account"].startswith(WELFARE)]
    for r in data["ledger"]:
        require(re.fullmatch(r"-?\d+\.\d{2}", r["usd"]), f"Invalid dollar amount on {r['id']}")
    require(all(r["state"] == "FL" for r in data["florida"]), "Wrong welfare state")
    return data


def csv_value(value):
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    s = str(value)
    if s.lstrip().startswith(("=", "+", "-", "@")) and not re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        return "'" + s
    return s


def check_table(root, key, rows):
    by_id = {r["id"]: r for r in rows}
    require(rows and all(by_id) and len(by_id) == len(rows), f"{key} IDs missing or duplicated")
    remaining = set(by_id)
    with (root / (key + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream, strict=True)
        require(sorted(table.fieldnames or []) == sorted(rows[0]), f"{key}.csv columns differ")
        for row in table:
            ident = row["id"]
            require(ident in remaining, f"{key}.csv unexpected or duplicate ID {ident}")
            expected = {k: csv_value(v) for k, v in by_id[ident].items()}
            require(row == expected, f"{key}.csv differs from records.js at {ident}")
            remaining.remove(ident)
    require(not remaining, f"{key}.csv missing {len(remaining)} rows")
    return set(by_id)


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids, self.sections = set(), set()
        self.refs, self.anchors, self.content = [], [], []
        self.anchor = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
            if tag == "section":
                self.sections.add(a["id"])
        if tag == "a":
            if "name" in a:
                self.ids.add(a["name"])
            self.anchor = [a.get("href", ""), ""]
            self.anchors.append(self.anchor)
        self.refs.extend(a[k] for k in ("href", "src", "poster") if a.get(k))
        if "srcset" in a:
            self.refs.extend(v.split()[0] for v in a["srcset"].split(",") if v.strip())
        if tag == "meta":
            self.content.append(a.get("content", ""))
            if a.get("property", a.get("name")) in ("og:image", "twitter:image"):
                self.refs.append(a["content"])

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None

    def handle_data(self, s):
        if self.anchor is not None:
            self.anchor[1] += s
        self.content.append(s)


def check_path(root, pages, origin, ref):
    parts = urlsplit(ref)
    if parts.scheme in ("https", "http", "mailto", "tel", "data"):
        return
    rel = unquote(parts.path)
    require(not parts.scheme and not parts.netloc and not rel.startswith("/") and "\\" not in rel,
            f"{origin.name} requires a relative path for {ref}")
    target = origin.parent / rel if rel else origin
    if target.is_dir():
        target /= "index.html"
    resolved = target.resolve()
    require(root in resolved.parents and resolved.is_file(), f"{origin.name} missing target {ref}")
    # Check spelling even on case-insensitive development machines.
    for item in [target, *target.parents]:
        if item == root:
            break
        if item.name != "..":
            require(any(p.name == item.name for p in item.parent.iterdir()), f"Wrong case in {ref}")
    anchor = unquote(parts.fragment)
    if anchor and resolved in pages:
        require(anchor in pages[resolved].ids, f"{origin.name} missing HTML anchor {ref}")


def check_counts(page, data, films):
    counts = {key: len(data[key]) for key in TABLES}
    for key, total in counts.items():
        labels = [s for u, s in page.anchors if urlsplit(u).path in (key+".csv", "./"+key+".csv")]
        require(labels, f"Missing {key}.csv download")
        for s in labels:
            values = re.findall(r"\d+(?:,\d{3})*", s)
            require(len(values) == 1 and int(values[0].replace(",", "")) == total,
                    f"Homepage {key}.csv count should be {total}")
    # The State ring includes one central company alongside the state nodes.
    counts.update(states=len(data["routes"]["State ring"]["points"])-1, films=len(films.sections))
    words = "zero one two three four five six seven eight nine ten eleven twelve".split()
    number = r"\b(\d+(?:,\d{3})*|" + "|".join(words) + r")\s+"
    labels = {"ledger": r"(?:(?:financial|ledger) )?(?:entries|rows)",
              "florida": r"florida welfare (?:entries|rows)", "edges": "connections",
              "cards": r"people, places|map cards", "states": "states", "films": "films"}
    body = " ".join(page.content).lower()
    for key, label in labels.items():
        for value in re.findall(number + "(?:" + label + r")\b", body):
            n = words.index(value) if value in words else int(value.replace(",", ""))
            require(n == counts[key], f"Homepage {key} count should be {counts[key]}")


def verify(root):
    root = root.resolve()
    data = read_records(root)
    ids = {key: check_table(root, key, data[key]) for key in TABLES}
    for edge in data["edges"]:
        require({edge["from"], edge["to"]} <= ids["cards"], f"Missing endpoint on {edge['id']}")
    for name, view in data["routes"].items():
        require(set(view["points"]) <= ids["cards"] and set(view["links"]) <= ids["edges"],
                f"Dangling reference in view {name}")
    pages = {p: Page(p.read_text(encoding="utf-8")) for p in root.rglob("*.html")}
    home = root / "index.html"
    check_counts(pages[root / "archive-home.html"], data, pages[root / "films-archive.html"])
    for file, page in pages.items():
        for ref in set(page.refs):
            check_path(root, pages, file, ref)
    local = set()
    for item in data["cards"] + data["edges"] + data["ledger"]:
        for ref in item.get("sources", [item]):
            require(ref.get("url") or ref.get("local"), f"Missing source on {item['id']}")
            if ref.get("url"):
                u = urlsplit(ref["url"])
                require(u.scheme == "https" and u.hostname and not u.username, "Invalid record URL")
            if ref.get("local"):
                require(not urlsplit(ref["local"]).scheme, "Invalid excerpt path")
                local.add(ref["local"])
    for path in local:
        check_path(root, pages, home, path)
    print("PASS", ", ".join(f"{len(ids[k]):,} {k}" for k in TABLES))


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        sys.exit(f"FAIL {exc}")

