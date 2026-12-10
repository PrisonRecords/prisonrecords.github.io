#!/usr/bin/env python3
"""Rebuild the public notebook from its public Markdown index.

The public index schema deliberately excludes native note IDs/revisions. This
script does not connect to Trilium or rewrite native state. Run it on the staged
public repository, then review and publish the generated changes together.

Uses the existing Python-Markdown installation (tables/fences/toc extensions).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit


PUBLIC_FIELDS = ["title", "evidence_path", "export_path", "public_markdown_sha256"]
GEO_PATH = "Pipeline/ICE and federal funding/Emergency procurement and detention spending/03 - GEO Group ICE funding and political contributions"
SITE = "https://prisonrecords.github.io/"
REPO_WEB = "https://github.com/PrisonRecords/prisonrecords.github.io/blob/main/"
NOTES_RE = re.compile(r'(<script\b[^>]*\bid=["\']notes["\'][^>]*>)(.*?)(</script>)', re.S)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes, expected: bytes | None) -> None:
    current = path.read_bytes() if path.exists() else None
    if current != expected:
        raise RuntimeError(f"Concurrent change: {path}")
    if current == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".notebook-build.tmp")
    if temp.exists():
        raise RuntimeError(f"Unresolved previous build file: {temp}")
    temp.write_bytes(data)
    if (path.read_bytes() if path.exists() else None) != expected:
        temp.unlink()
        raise RuntimeError(f"Concurrent change before replacement: {path}")
    os.replace(temp, path)
    if path.read_bytes() != data:
        raise RuntimeError(f"Write/readback mismatch: {path}")


def safe_relative(value: str, *, allow_root: bool = False) -> str:
    if allow_root and value == ".":
        return value
    if not value or "\\" in value or value.startswith("/") or ":" in value:
        raise ValueError(f"Unsafe repository path: {value!r}")
    parts = PurePosixPath(value).parts
    if ".." in parts or "." in parts:
        raise ValueError(f"Unsafe repository path: {value!r}")
    return value


def source_title(md: str, fallback: str) -> str:
    match = re.search(r"(?m)^#\s+(.+?)\s*#*\s*$", md)
    return match.group(1) if match else fallback


def encode_path(path: str) -> str:
    return quote(unquote(path), safe="/:@-._~!$&'()*+,;=")


def public_copy(md: str, origin: str) -> str:
    """Keep copied prose and receipts, relocating only relative Markdown URLs.

    GEO's existing canonical page has relative record/image links. A second copy
    in Trilium adds a path component, so preserve their original destination as
    absolute public URLs. The full original remains in its canonical folder.
    """
    origin_dir = posixpath.dirname(origin)

    def convert(match: re.Match[str]) -> str:
        raw = match.group("url")
        target = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return match.group(0)
        resolved = posixpath.normpath(posixpath.join(origin_dir, unquote(parsed.path)))
        if resolved.startswith("../"):
            raise ValueError(f"Copy link escapes repository: {target}")
        # GitHub renders Markdown; the Pages endpoint serves the linked HTML.
        if resolved.endswith("README.md"):
            resolved = resolved[:-len("README.md")] + "index.html"
        result = SITE + encode_path(resolved)
        if parsed.query:
            result += "?" + parsed.query
        if parsed.fragment:
            result += "#" + parsed.fragment
        return match.group("prefix") + result + match.group("suffix")

    # Match the destination boundary so both the image and outer link in a
    # clickable image ([![caption](image)](image)) are relocated.
    pattern = r'(?P<prefix>\]\()(?P<url><[^>\n]+>|[^\s()]+)(?P<suffix>(?:\s+["\'][^\n]*?["\'])?\))'
    md = re.sub(pattern, convert, md)
    return md


def prepare_entries(repo: Path, rows: list[dict[str, str]], add_geo: bool) -> tuple[list[dict[str, str]], dict[str, bytes], list[dict[str, str]]]:
    by_path = {row["evidence_path"]: row for row in rows}
    if len(by_path) != len(rows):
        raise ValueError("Duplicate public evidence paths")
    additions: dict[str, bytes] = {}
    addition_records: list[dict[str, str]] = []

    def add(path: str, title: str, data: bytes, reason: str, source: str = "") -> None:
        export = "Trilium/README.md" if path == "." else "Trilium/" + path + "/README.md"
        row = dict(title=title, evidence_path=path, export_path=export, public_markdown_sha256=sha(data))
        if path in by_path:
            return
        rows.append(row)
        by_path[path] = row
        if (repo / export).exists():
            if (repo / export).read_bytes() != data:
                raise ValueError(f"Existing unindexed mirror differs: {export}")
        else:
            additions[export] = data
        addition_records.append(dict(path=path, export_path=export, reason=reason, canonical_source=source, public_markdown_sha256=sha(data)))

    if "." not in by_path:
        root_data = (repo / "Trilium/README.md").read_bytes()
        add(".", source_title(root_data.decode("utf-8-sig"), "Legal notebook"), root_data, "Index existing notebook root")

    if add_geo and GEO_PATH not in by_path:
        source = GEO_PATH + "/README.md"
        source_bytes = (repo / source).read_bytes()
        md = public_copy(source_bytes.decode("utf-8-sig"), source)
        add(GEO_PATH, source_title(md, "GEO Group: ICE funding and political contributions"), md.encode("utf-8"), "Mirror existing published case", source)

    # Generate navigation only for missing ancestors. Every original note keeps
    # its existing path identity; this repairs inaccessible orphan branches.
    required: set[str] = set()
    for path in list(by_path):
        if path == ".":
            continue
        parts = path.split("/")
        required.update("/".join(parts[:i]) for i in range(1, len(parts)))
    for path in sorted(required - set(by_path), key=lambda value: (value.count("/"), value)):
        children = sorted(x for x in (set(by_path) | required) if x != path and x.rsplit("/", 1)[0] == path)
        title = path.rsplit("/", 1)[-1]
        lines = ["# " + title, "", "## Evidence in this branch", ""]
        for child in children:
            child_title = by_path.get(child, {}).get("title", child.rsplit("/", 1)[-1])
            lines.append(f"- [{child_title}]({quote(child.rsplit('/', 1)[-1], safe='')}/README.md)")
        lines.extend(["", "[Start the investigation](https://prisonrecords.github.io/) · [Evidence map](https://prisonrecords.github.io/Map/map.html)", ""])
        data = "\n".join(lines).encode("utf-8")
        existing = repo / ("Trilium/" + path + "/README.md")
        if existing.exists():
            data = existing.read_bytes()
            title = source_title(data.decode("utf-8-sig"), title)
        add(path, title, data, "Restore missing navigation parent")
    return rows, additions, addition_records


class LinkRewriter(HTMLParser):
    """Resolve links from each Markdown source into the notebook's location."""
    def __init__(self, repo: Path, origin: str, key: str, lookup: dict[str, str], repository_paths: set[str] | None = None):
        super().__init__(convert_charrefs=False)
        self.repo, self.origin, self.key, self.lookup = repo, origin, key, lookup
        self.repository_paths = repository_paths
        self.output: list[str] = []
        self.blocked_depth = 0

    def exists(self, path: str) -> bool:
        return path in self.repository_paths if self.repository_paths is not None else (self.repo / path).exists()

    def link(self, raw: str, is_image: bool = False) -> str:
        parsed = urlsplit(html.unescape(raw))
        if parsed.scheme or parsed.netloc:
            if parsed.scheme.lower() in {"javascript", "vbscript"}:
                return "#"
            return raw
        if not parsed.path:
            if parsed.fragment:
                if parsed.fragment.startswith("note="):
                    return "#" + parsed.fragment
                return "#note=" + quote(self.key, safe="") + "&section=" + quote(unquote(parsed.fragment), safe="")
            return raw
        absolute = posixpath.normpath(posixpath.join(posixpath.dirname(self.origin), unquote(parsed.path)))
        if parsed.path.startswith("/"):
            absolute = unquote(parsed.path).lstrip("/")
        if absolute.startswith("../"):
            return raw
        if not self.exists(absolute) and absolute.startswith("Trilium/"):
            fallback = absolute[len("Trilium/"):]
            if self.exists(fallback) or fallback in self.lookup:
                absolute = fallback
        note_key = self.lookup.get(absolute)
        if note_key is not None and not is_image:
            result = "#note=" + quote(note_key, safe="")
            if parsed.fragment:
                result += "&section=" + quote(unquote(parsed.fragment), safe="")
            return result
        if absolute.endswith(".md") and not is_image:
            html_page = absolute[:-len("README.md")] + "index.html" if absolute.endswith("README.md") else absolute[:-3] + ".html"
            if self.exists(html_page):
                absolute = html_page
            else:
                result = REPO_WEB + encode_path(absolute)
                if parsed.fragment:
                    result += "#" + parsed.fragment
                return result
        relative = posixpath.relpath(absolute, "Trilium")
        return urlunsplit(("", "", encode_path(relative), parsed.query, parsed.fragment))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "iframe", "object", "embed"}:
            self.blocked_depth += 1
            return
        if self.blocked_depth:
            return
        clean = []
        for name, value in attrs:
            if name.lower().startswith("on"):
                continue
            if value is not None and name in {"href", "src"}:
                value = self.link(value, is_image=name == "src")
            clean.append(" " + name + ("" if value is None else '="' + html.escape(value, quote=True) + '"'))
        self.output.append("<" + tag + "".join(clean) + ">")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "iframe", "object", "embed"}:
            self.blocked_depth = max(0, self.blocked_depth - 1)
            return
        if not self.blocked_depth:
            self.output.append("</" + tag + ">")

    def handle_data(self, data: str) -> None:
        if not self.blocked_depth:
            self.output.append(data)

    def handle_entityref(self, name: str) -> None:
        if not self.blocked_depth:
            self.output.append("&" + name + ";")

    def handle_charref(self, name: str) -> None:
        if not self.blocked_depth:
            self.output.append("&#" + name + ";")

    def handle_comment(self, data: str) -> None:
        if not self.blocked_depth:
            self.output.append("<!--" + data + "-->")


def render_notes(repo: Path, rows: list[dict[str, str]], additions: dict[str, bytes], repository_paths: set[str] | None = None) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    import markdown
    from markdown.extensions.toc import slugify_unicode

    lookup: dict[str, str] = {}
    for row in rows:
        lookup[row["export_path"]] = row["evidence_path"]
        if row["evidence_path"] != ".":
            lookup[row["evidence_path"] + "/README.md"] = row["evidence_path"]
    notes, inputs, changed_hashes = [], [], []
    for row in rows:
        path = safe_relative(row["evidence_path"], allow_root=True)
        export = safe_relative(row["export_path"])
        if not export.startswith("Trilium/") or not export.endswith(".md"):
            raise ValueError(f"Not a public notebook Markdown export: {export}")
        data = additions.get(export)
        if data is None:
            data = (repo / export).read_bytes()
        actual = sha(data)
        if row["public_markdown_sha256"] != actual:
            changed_hashes.append(export)
            row["public_markdown_sha256"] = actual
        md = data.decode("utf-8-sig")
        title = row["title"]
        if path == ".":
            title = source_title(md, title)
            row["title"] = title
        rendered = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists", "md_in_html", "toc"], extension_configs={"toc": {"slugify": slugify_unicode}})
        first = re.match(r"^<h1(?:\s[^>]*)?>(.*?)</h1>\s*", rendered, re.S)
        if first and html.unescape(re.sub(r"<[^>]+>", "", first.group(1))) == title:
            rendered = rendered[first.end():]
        else:
            rendered = re.sub(r"<(/?)h1(\b[^>]*)>", r"<\1h2\2>", rendered)
        rewriter = LinkRewriter(repo, export, path, lookup, repository_paths)
        rewriter.feed(rendered)
        rewriter.close()
        notes.append({"p": path, "t": title, "h": "".join(rewriter.output)})
        inputs.append({"path": export, "sha256": actual, "bytes": len(data)})
    return notes, inputs, changed_hashes


def install_route_fix(document: str) -> str:
    # Replace only the existing route decoder and same-note fragment behavior.
    old = "function show(){let key='.';try{key=decodeURIComponent(location.hash.replace(/^#note=/,''))||'.'}catch{}const n=notes.get(key);"
    new = "function show(){let key='.',section='';try{const state=new URLSearchParams(location.hash.slice(1));key=state.get('note')||'.';section=state.get('section')||''}catch{}const n=notes.get(key);"
    if old in document:
        document = document.replace(old, new, 1)
    elif new not in document:
        raise ValueError("Notebook route implementation changed; review current template")
    old_end = "document.title=n.t+' · PrisonRecords'}"
    new_end = "document.title=n.t+' · PrisonRecords';if(section)requestAnimationFrame(()=>{const target=document.getElementById(section);if(target)target.scrollIntoView({block:'start'})})}"
    if old_end in document:
        document = document.replace(old_end, new_end, 1)
    elif new_end not in document:
        raise ValueError("Notebook view implementation changed; review current template")
    # Unknown top-level branches sort after the established topics.
    document = document.replace("order.indexOf(a.t)-order.indexOf(b.t)", "(order.includes(a.t)?order.indexOf(a.t):99)-(order.includes(b.t)?order.indexOf(b.t):99)||a.t.localeCompare(b.t)")
    return document


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Default: REPO/Trilium/index.html")
    parser.add_argument("--manifest", type=Path, help="Default: REPO/Trilium/notebook-build.json")
    parser.add_argument("--repository-paths", type=Path, help="Optional newline-separated full tracked path list, for snapshots that omit binary assets")
    parser.add_argument("--no-add-geo", action="store_true", help="Require callers to have already integrated GEO's public mirror")
    args = parser.parse_args()
    repo = args.repo.resolve()
    index_path = repo / "Trilium/NOTE_INDEX.csv"
    before_index = index_path.read_bytes()
    reader = csv.DictReader(io.StringIO(before_index.decode("utf-8-sig")))
    if reader.fieldnames != PUBLIC_FIELDS:
        raise ValueError("This is not the public note index schema. Refusing native/private index.")
    rows = list(reader)
    before_paths = {row["evidence_path"] for row in rows}
    for row in rows:
        if set(row) != set(PUBLIC_FIELDS):
            raise ValueError("Unexpected index fields")
    template_path = repo / "Trilium/index.html"
    template_bytes = template_path.read_bytes()
    template = template_bytes.decode("utf-8-sig")
    match = NOTES_RE.search(template)
    if not match:
        raise ValueError("Existing notebook data block not found")
    old_notes = json.loads(match.group(2))
    old_paths = {row["p"] for row in old_notes}
    if not old_paths <= (before_paths | {"."}):
        raise ValueError("Index omits existing notebook identities: " + repr(sorted(old_paths - before_paths)))

    rows, additions, addition_records = prepare_entries(repo, rows, not args.no_add_geo)
    repository_paths = set(args.repository_paths.read_text(encoding="utf-8-sig").splitlines()) if args.repository_paths else None
    if repository_paths is not None:
        repository_paths.update(additions)
    notes, inputs, repaired_hashes = render_notes(repo, rows, additions, repository_paths)
    paths = {row["p"] for row in notes}
    if len(paths) != len(notes) or not before_paths <= paths or not old_paths <= paths:
        raise ValueError("Notebook identity preservation failed")
    for path in paths:
        parent = path.rsplit("/", 1)[0] if "/" in path else "."
        if path != "." and parent not in paths:
            raise ValueError("Missing notebook parent: " + parent)
    payload = json.dumps(notes, ensure_ascii=False, separators=(",", ":")).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    document = template[:match.start(2)] + payload + template[match.end(2):]
    document = install_route_fix(document)
    responsive_media = "#body img,#body svg,#body video{max-width:100%;height:auto}"
    if responsive_media not in document:
        document = document.replace("</style>", responsive_media + "\n</style>", 1)
    # Keep existing styling and reader controls; add the current entry link if
    # absent, and make the current note total visible before a search.
    if '<a href="../index.html">Start here</a>' not in document:
        document = document.replace('<strong>PRISONRECORDS</strong>', '<strong>PRISONRECORDS</strong><a href="../index.html">Start here</a>', 1)
    default_count = f"{len(notes):,} notes"
    document = re.sub(r"count\.textContent=(?:''|\"[0-9,]+ notes\"|rows\.length\.toLocaleString\(\)\+' notes');if\(!term\)return;", "count.textContent=rows.length.toLocaleString()+' notes';if(!term)return;", document, count=1)
    document = re.sub(r'(<p id="count" aria-live="polite">).*?(</p>)', lambda m: m.group(1) + default_count + m.group(2), document, count=1)
    output_bytes = document.encode("utf-8")
    reloaded = json.loads(NOTES_RE.search(document).group(2))
    if reloaded != notes:
        raise ValueError("Embedded data serialization readback failed")
    out_csv = io.StringIO(newline="")
    writer = csv.DictWriter(out_csv, fieldnames=PUBLIC_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    output_index = out_csv.getvalue().encode("utf-8")
    manifest = {
        "schema": "prisonrecords.public-notebook.v1",
        "notes": len(notes),
        "previous_browser_notes": len(old_notes),
        "previous_index_notes": len(before_paths),
        "added_index_notes": addition_records,
        "existing_paths_preserved": True,
        "all_parents_resolve": True,
        "index_hashes_reconciled": repaired_hashes,
        "input_index_sha256": sha(before_index),
        "index_sha256": sha(output_index),
        "html_sha256": sha(output_bytes),
        "public_markdown_inputs": inputs,
        "native_trilium": "Not modified by this public export builder",
    }
    output = args.output or template_path
    manifest_path = args.manifest or repo / "Trilium/notebook-build.json"
    # All semantic checks above precede the first write.
    for path, data in additions.items():
        atomic_write(repo / path, data, None)
    atomic_write(index_path, output_index, before_index)
    atomic_write(output, output_bytes, template_bytes if output == template_path else (output.read_bytes() if output.exists() else None))
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomic_write(manifest_path, manifest_bytes, manifest_path.read_bytes() if manifest_path.exists() else None)
    if sha(output.read_bytes()) != manifest["html_sha256"] or sha(index_path.read_bytes()) != manifest["index_sha256"]:
        raise ValueError("Published-candidate readback failed")
    print(json.dumps({key: manifest[key] for key in ["notes", "previous_browser_notes", "previous_index_notes", "existing_paths_preserved", "all_parents_resolve"]}, ensure_ascii=True))
    print(json.dumps({"added": len(addition_records), "repaired_index_hashes": len(repaired_hashes), "output": str(output), "manifest": str(manifest_path)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
