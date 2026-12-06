"""Export the local evidence board as an editable, uncompressed draw.io diagram."""
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
COLORS = {
    "Organization": "#22588C",
    "Person": "#71458E",
    "Event": "#8D521A",
    "Evidence": "#14665A",
    "Note": "#3F6275",
}


def _card_properties(card, attachments, relative=True):
    urls = [ref["url"] for ref in card.get("urls", [])]
    pdfs = []
    for ref in card.get("pdfs", []):
        href = ref["href"]
        meta = attachments.get(href) or {}
        local = meta.get("path") or (href if href.startswith(("evidence/", "interstate/", "ruston/", "governors/")) else None)
        location = (local if relative else str((ROOT / local).resolve())) if local else "No local copy"
        pdfs.append(ref.get("title", "PDF") + "\n" + location)
        if meta.get("source_url"):
            urls.append(meta["source_url"])
    return dict(
        title=card["name"], category=card["kind"], caption=card.get("caption", ""),
        notes=card.get("notes", ""), urls="\n".join(dict.fromkeys(urls)),
        pdfs="\n\n".join(pdfs),
    )


def _card_label(props, color):
    category = escape(props["category"].upper())
    title = escape(props["title"]).replace("\n", "<br>")
    caption = escape(props["caption"]).replace("\n", "<br>")
    return (
        f'<div style="line-height:1.18;overflow-wrap:anywhere">'
        f'<div style="font-size:11px;color:{color}"><b>{category}</b></div>'
        f'<div style="font-size:15px;margin:6px 0;color:#152637"><b>{title}</b></div>'
        f'<div style="font-size:12px;color:#384D62">{caption}</div></div>'
    )


def _check(path, cards, edges):
    objects = ET.parse(path).findall("./diagram/mxGraphModel/root/object")
    vertices = {n.get("id") for n in objects if n.find("mxCell").get("vertex") == "1"}
    pairs = {}
    for n in objects:
        cell = n.find("mxCell")
        if cell.get("edge") == "1":
            pair = cell.get("source"), cell.get("target")
            if any(endpoint not in vertices for endpoint in pair):
                raise ValueError(f"Connection {n.get('id')} references a missing card.")
            pairs[n.get("id")] = pair
    if (vertices != {c["id"] for c in cards} or
            pairs != {e["id"]: (e["from"], e["to"]) for e in edges} or
            len(objects) != len(cards) + len(edges)):
        raise ValueError("The exported diagram does not match the board.")


def export_diagram(board, path, attachments, relative=True):
    """Write a standalone diagram. Evidence paths refer to the original archive."""
    cards = board["cards"]
    edges = board["connections"]
    ids = [item["id"] for item in cards + edges]
    if len(set(ids)) != len(ids) or set(ids) & {"", "0", "1"}:
        raise ValueError("Every card and connection needs a distinct draw.io ID.")
    mxfile = ET.Element("mxfile", host="Electron", compressed="false")
    diagram = ET.SubElement(mxfile, "diagram", id="legal-board", name=board["title"])
    model = ET.SubElement(diagram, "mxGraphModel", page="0", grid="0", guides="1",
                          tooltips="1", connect="1", arrows="1", background="#F5F7FA")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    # Keep lines behind the cards. Endpoints stay attached when a card is moved.
    for edge in edges:
        start = "classic" if edge.get("start") else "none"
        end = "classic" if edge.get("end", True) else "none"
        obj = ET.SubElement(root, "object", id=edge["id"], label=edge.get("label", ""),
                            title=edge.get("title", ""), notes=edge.get("notes", ""))
        style = (f"startArrow={start};endArrow={end};html=0;strokeColor=#687E92;"
                 "strokeWidth=1.5;fontSize=11;fontColor=#24384B;labelBackgroundColor=#FFFFFF;")
        if edge.get("gap"):style+="dashed=1;strokeColor=#ae5717;"
        if edge.get("pdfs"):obj.set("pdfs",_card_properties(dict(name="",kind="Evidence",pdfs=edge["pdfs"]),attachments,relative)["pdfs"])
        cell = ET.SubElement(obj, "mxCell", parent="1", edge="1", style=style,
                             source=edge["from"], target=edge["to"])
        ET.SubElement(cell, "mxGeometry", {"as": "geometry", "relative": "1"})

    offset_x = 40 - min((c["x"] for c in cards), default=0)
    offset_y = 40 - min((c["y"] for c in cards), default=0)
    for card in cards:
        props = _card_properties(card, attachments,relative)
        color = COLORS.get(props["category"], COLORS["Note"])
        obj = ET.SubElement(root, "object", id=card["id"], label=_card_label(props, color), **props)
        if card["kind"]=="Person" or card.get("person_badge"):
            import base64
            party=card.get("party","Party unverified")
            color={"Republican":"#b31e37","Democratic":"#185abc","Independent":"#685394"}.get(party,"#6b7a8d")
            image=''
            if card.get("portrait"):
                f=(ROOT/card["portrait"]).resolve()
                if f.is_relative_to(ROOT) and f.suffix=='.png':
                    image='<img width="46" height="46" align="left" src="data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode()+'"/>'
            obj.set('label',image+_card_label(dict(props,category=party),color))
        style = (f"rounded=1;arcSize=8;strokeColor={color};strokeWidth=2;fillColor=#FFFFFF;"
                 "html=1;whiteSpace=wrap;align=left;verticalAlign=middle;spacing=10;"
                 "fontFamily=Arial;fontColor=#152637;")
        cell = ET.SubElement(obj, "mxCell", parent="1", vertex="1", style=style)
        ET.SubElement(cell, "mxGeometry", {"as": "geometry"},
                      x=str(card["x"] + offset_x), y=str(card["y"] + offset_y),
                      width=str(card.get("width", 208)), height=str(card.get("height", 166)))

    target = Path(path)
    temporary = NamedTemporaryFile(dir=target.parent, delete=False)
    staged = Path(temporary.name)
    try:
        with temporary as stream:
            ET.ElementTree(mxfile).write(stream, encoding="utf-8", xml_declaration=True)
        _check(staged, cards, edges)
        # A pasted share link in user-edited notes must not leak into an export.
        origin = urlsplit(board.get("origin", ""))
        if origin.path.startswith("/s/"):
            key = origin.path.split("/")[2]
            if key and key.encode() in staged.read_bytes():
                raise ValueError("A card or connection contains the private board link. Remove it before exporting.")
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)
    return target

