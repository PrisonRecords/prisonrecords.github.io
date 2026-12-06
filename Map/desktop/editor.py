"""Local editor for the Louisiana investigation board. No network service required."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

from PySide6.QtCore import Qt, QUrl, QLockFile, QTimer
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QPlainTextEdit,
    QComboBox, QCompleter, QFileDialog, QScrollArea, QSplitter, QPushButton,
    QMessageBox, QListWidget, QMenu, QFrame
)
from canvas import Board

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "Working map.json"
KINDS = ["Note", "Evidence", "Person", "Organization", "Event"]

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def normalize(data):
    nodes = {n["id"]: n for n in data["cards"]}
    if len(nodes) != len(data["cards"]):
        raise ValueError("Duplicate card ID")
    ids = set(nodes)
    for n in nodes.values():
        n["count"] = 0
        n["position"] = f"translate({n['x']}px, {n['y']}px)"
    for edge in data["connections"]:
        if edge["id"] in ids:
            raise ValueError("Duplicate connection ID")
        ids.add(edge["id"])
        a, b = nodes[edge["from"]], nodes[edge["to"]]
        a["count"] += 1
        b["count"] += 1
        edge["title"] = f"{a['name']} ↔ {b['name']} · {edge['label']}"
        edge.pop("path", None)
    return nodes

def write_board(path, data):
    text = json.dumps(data,ensure_ascii=False,indent=2)
    temp = path.with_suffix(".tmp")
    with temp.open("w",encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp,path)

def button(row, label, handler, accent=False):
    b = QPushButton(label)
    if accent: b.setObjectName("accent")
    b.clicked.connect(lambda: handler())
    row.addWidget(b)
    return b

def text_label(row, value, role):
    label = QLabel(value)
    label.setTextFormat(Qt.PlainText)
    label.setObjectName(role)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextSelectableByMouse)
    row.addWidget(label)
    return label

def choice(cards, current=None):
    combo = QComboBox()
    combo.setEditable(True)
    combo.setInsertPolicy(QComboBox.NoInsert)
    for n in sorted(cards,key=lambda n:n["name"].casefold()):
        combo.addItem(n["name"],n["id"])
    combo.setCurrentIndex(combo.findData(current) if current else -1)
    combo.completer().setCompletionMode(QCompleter.PopupCompletion)
    combo.completer().setFilterMode(Qt.MatchContains)
    combo.completer().setCaseSensitivity(Qt.CaseInsensitive)
    return combo

class Window(QMainWindow):
    def __init__(self, path=WORK):
        super().__init__()
        self.path = path
        self.setWindowTitle("PRISON FOR MONEY  ·  Legal map")
        self.portable=(ROOT/"runtime"/"pythonw.exe").is_file()
        if self.portable:self.setWindowTitle("PRISON FOR MONEY  ·  Portable copy")
        self.resize(1450,900)
        self.attachments = load(ROOT/"attachments.json")
        self.data = load(path if path.exists() else ROOT/"shared_snapshot.json")
        self.nodes = normalize(self.data)
        if not path.exists(): write_board(path,self.data)
        self.undo_stack, self.redo_stack = [], []
        self.active = None
        self.setCentralWidget(QWidget())
        main = QVBoxLayout(self.centralWidget())
        main.setContentsMargins(14,12,14,8)
        top=QHBoxLayout()
        main.addLayout(top)
        self.search=QLineEdit()
        self.search.setPlaceholderText("Search cards, notes and connections   Ctrl+F")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.results)
        self.search.returnPressed.connect(self.first_result)
        top.addWidget(self.search,1)
        self.board=Board()
        button(top,"−",lambda:self.board.zoom(0.8)).setToolTip("Zoom out")
        button(top,"+",lambda:self.board.zoom(1.25)).setToolTip("Zoom in")
        button(top,"Fit",self.board.fit_all)
        self.routes=QComboBox()
        self.trace_root=None
        self.routes.addItems(["Full map",*self.data.get("routes",{}),"Trace card"])
        self.routes.currentTextChanged.connect(self.show_route)
        top.addWidget(self.routes)
        if "State ring" in self.data.get("routes",{}):
            button(top,"Ring",lambda:self.routes.setCurrentText("State ring")).setToolTip("LaSalle and eight states")
            button(top,"Compare",self.compare)
        if "mc-interstate" in self.nodes:
            button(top,"Interstate",self.interstate)
            button(top,"TX checks",self.checks)
        button(top,"New card",lambda:self.edit_card(None),True)
        button(top,"Connect",lambda:self.edit_edge(None))
        menu=QMenu(self)
        self.back=menu.addAction("Undo",lambda:self.restore(True))
        self.forward=menu.addAction("Redo",lambda:self.restore(False))
        menu.addAction("Export to draw.io…",self.export)
        self.pack_action=menu.addAction("Save standalone ZIP as…" if self.portable else "Update Desktop ZIP",self.pack)
        actions=QPushButton("Map")
        actions.setMenu(menu)
        top.addWidget(actions)
        for key,call in [("Ctrl+F",self.search.setFocus),("Ctrl+Z",lambda:self.restore(True)),
                         ("Ctrl+Y",lambda:self.restore(False)),("Ctrl+T",lambda:self.trace(self.active) if self.active in self.nodes else None),("F2",self.edit_current)]:
            action=QAction(self)
            action.setShortcut(QKeySequence(key))
            action.triggered.connect(lambda checked=False, cb=call:cb())
            self.addAction(action)
        split=QSplitter()
        split.addWidget(self.board)
        self.panel=QScrollArea()
        self.panel.setWidgetResizable(True)
        self.panel.setMinimumWidth(320)
        self.panel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        split.addWidget(self.panel)
        split.setSizes([1030,420])
        split.setStretchFactor(0,1)
        main.addWidget(split,1)
        self.footer=QLabel()
        self.footer.setObjectName("muted")
        main.addWidget(self.footer)
        self.board.picked.connect(lambda id_: self.select(id_,False))
        self.board.drilled.connect(self.drill)
        self.board.moved.connect(self.move_card)
        self.rebuild(next(iter(self.nodes),None))
        if self.active: QTimer.singleShot(0,self.start_view)

    def start_view(self):
        if "State ring" in self.data.get("routes",{}) and not set(sys.argv).intersection({"--trace","--interstate","--ruston"}):
            self.routes.setCurrentText("State ring")
            QTimer.singleShot(550,lambda:self.board.fit_all() if self.routes.currentText()=="State ring" else None)
            return
        if "--governors" in sys.argv and "Governors" in self.data.get("routes",{}):
            self.routes.setCurrentText("Governors")
            QTimer.singleShot(550,lambda:self.board.fit_all() if self.routes.currentText()=="Governors" else None)
            return
        if "--trace" in sys.argv and "r-office" in self.nodes:
            self.trace("r-office")
            QTimer.singleShot(550,lambda:self.board.fit_all() if self.active=="r-office" and self.route and self.route.get("trace") else None)
            return
        if "--ruston" in sys.argv and self.routes.count()>1:
            self.routes.setCurrentIndex(1)
            return
        if "--interstate" in sys.argv and "mc-interstate" in self.nodes:
            self.interstate()
            return
        n=self.nodes[self.active]
        self.board.focus_id(self.active,True)
        above=n["y"]-min(card["y"] for card in self.nodes.values())
        scale=self.board.transform().m11()
        half=self.board.viewport().height()/(2*scale)
        if above+n["height"]/2 < half-40:
            self.board.centerOn(n["x"]+n["width"]/2,n["y"]-above+half-40)

    def interstate(self):
        self.routes.setCurrentIndex(0)
        if "mc-interstate" not in self.nodes:
            self.board.fit_all()
            return
        self.select("mc-interstate",False)
        n=self.nodes["mc-interstate"]
        view=self.board
        scale=min(1.2,view.viewport().width()/1140)
        view.resetTransform()
        view.scale(scale,scale)
        view.centerOn(n["x"]+n["width"]/2,n["y"]+view.viewport().height()/(2*scale)-22)

    def checks(self):
        from register_view import Register
        Register(self,ROOT).exec()

    def compare(self):
        from comparison import Compare
        Compare(self).exec()

    def drill(self,key):
        n=self.nodes[key]
        if n.get("profile") and not n.get("topics"):
            self.open_state(n["profile"])
        elif self.routes.currentText()=="State ring":
            self.routes.setCurrentText("All state clusters")
        else:self.trace(key)

    def open_state(self,state):
        from PySide6.QtCore import QRectF
        self.routes.setCurrentText("All state clusters")
        group=next(g for g in self.route["sectors"] if g["state"]==state)
        self.select(group["gov"],False)
        self.board.fitInView(QRectF(*group["rect"]).adjusted(-26,-26,26,26),Qt.KeepAspectRatio)

    def show_route(self,key):
        if key=="Trace card":
            self.trace_root=self.active if self.active in self.nodes else self.edges.get(self.active,{}).get("from",next(iter(self.nodes),None))
        self.paint_route()
        self.select(next(iter(self.board.nodes),None),False)
        self.board.fit_all()

    def paint_route(self):
        self.route=self.data.get("routes",{}).get(self.routes.currentText())
        if self.routes.currentText()=="Trace card":
            if self.trace_root in self.nodes:
                self.route=trace_route(self.data,self.trace_root)
                self.board.reset(slice_route(self.data,self.route))
                self.footer.setText(f"{len(self.route['links'])} direct connections   ·   Select a line for details   ·   Dashed = unverified   ·   Trace a neighbor to keep going   ·   Layout is temporary")
                return
            self.routes.blockSignals(True)
            self.routes.setCurrentIndex(0)
            self.routes.blockSignals(False)
        self.board.reset(slice_route(self.data,self.route) if self.route else self.data)
        self.footer.setText("Select any line for evidence   ·   Dashed = unverified   ·   Drag to arrange this view   ·   Card edits apply to the whole map" if self.route else f"{len(self.nodes)} cards   ·   {len(self.edges)} connections     |     Drag to move or pan    ·    Scroll to zoom    ·    F2 to edit    ·    Changes saved locally")

    def rebuild(self,active):
        self.nodes=normalize(self.data)
        self.edges={e["id"]:e for e in self.data["connections"]}
        self.back.setEnabled(bool(self.undo_stack))
        self.forward.setEnabled(bool(self.redo_stack))
        self.paint_route()
        self.select(active,False)

    def commit(self,data,active):
        try:
            normalize(data)
            write_board(self.path,data)
        except (OSError,ValueError,KeyError) as e:
            QMessageBox.critical(self,"Could not save",str(e))
            self.rebuild(self.active)
            return False
        self.undo_stack.append((self.data,self.active))
        self.undo_stack=self.undo_stack[-60:]
        self.redo_stack.clear()
        self.data=data
        self.rebuild(active)
        return True

    def restore(self,undo):
        src,dest=(self.undo_stack,self.redo_stack) if undo else (self.redo_stack,self.undo_stack)
        if not src:return
        data,active=src[-1]
        try: write_board(self.path,data)
        except OSError as e:
            QMessageBox.warning(self,"Could not save",str(e))
            return
        dest.append((self.data,self.active))
        src.pop()
        self.data=data
        self.rebuild(active)

    def pane(self):
        page=QWidget()
        page.setObjectName("panel")
        self.panel.setWidget(page)
        layout=QVBoxLayout(page)
        layout.setSizeConstraint(layout.SizeConstraint.SetMinimumSize)
        layout.setContentsMargins(20,16,20,20)
        layout.setSpacing(12)
        return layout

    def item(self,layout,title,run,edge=None):
        box=QFrame()
        box.setMinimumHeight(48)
        box.setObjectName("row")
        row=QHBoxLayout(box)
        row.setContentsMargins(10,6,10,6)
        text_label(row,title,"item")
        tools=QVBoxLayout()
        row.addLayout(tools)
        button(tools,"Open",run).setFixedWidth(62)
        if edge:
            button(tools,"Link",lambda:self.select(edge["id"])).setToolTip("Inspect or edit this connection")
        layout.addWidget(box)

    def results(self,query):
        query=query.strip().casefold()
        if not query:
            self.select(self.active,False)
            return
        hits=[]
        for n in self.nodes.values():
            if query in n["name"].casefold():hits.append((0,n["name"],n["id"]))
            elif query in (n["caption"]+" "+n["notes"]).casefold():hits.append((2,n["name"],n["id"]))
        for e in self.edges.values():
            if query in e['label'].casefold():hits.append((1,e['title'],e['id']))
        hits.sort()
        self.matches=[x[2] for x in hits]
        col=self.pane()
        text_label(col,f"Matches   {len(hits)}","section")
        for _,title,id_ in hits:self.item(col,title,lambda i=id_:self.select(i))
        col.addStretch()

    def first_result(self):
        if self.search.text().strip() and self.matches:self.select(self.matches[0])

    def select(self,id_,center=True):
        if self.route and id_ and id_ not in self.board.nodes and id_ not in self.board.edges:
            self.routes.setCurrentIndex(0)
            center=True
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.active=id_
        col=self.pane()
        if id_ not in self.nodes and id_ not in self.edges:
            text_label(col,"Select a card or connection to inspect and edit it.","body")
            col.addStretch()
            return
        self.board.focus_id(id_,center)
        if self.routes.currentText() in ("State ring","All state clusters"):
            self.footer.setText("Double-click a state to explore   ·   Ring returns to overview   ·   Ctrl+T traces a card   ·   Dashed = unresolved   ·   Spokes show geography")
        n=self.nodes.get(id_)
        edge=self.edges.get(id_)
        text_label(col,n["kind"].upper() if n else "CONNECTION","section")
        text_label(col,n["name"] if n else edge["label"],"title")
        if n and (n.get("person_badge") or n["kind"]=="Person"):
            from canvas import portrait,PARTIES
            photo=portrait(n)
            tag=QLabel(n.get("party") or "Party unverified")
            tag.setStyleSheet("color:"+PARTIES.get(n.get("party"),"#abbaca")+";font-weight:600;")
            identity=QHBoxLayout()
            col.addLayout(identity)
            if not photo.isNull():
                pic=QLabel()
                pic.setPixmap(photo.scaled(86,86,Qt.KeepAspectRatio,Qt.SmoothTransformation))
                identity.addWidget(pic)
            else:tag.setText(tag.text()+"  ·  No verified portrait")
            identity.addWidget(tag,1)
        if n and n["caption"]: text_label(col,n["caption"],"muted")
        if n and n.get("profile"):
            button(col,"Explore "+n["profile"],lambda:self.open_state(n["profile"]),True)
        if self.routes.currentText()=="State ring":
            button(col,"Expand all eight states",lambda:self.routes.setCurrentText("All state clusters"))
        if n and n.get("topics") in ("business","campaign"):
            button(col,"Show connected names",lambda:self.trace(id_),True)
        row=QHBoxLayout()
        col.addLayout(row)
        button(row,"Edit card" if n else "Edit connection",self.edit_current,True)
        button(row,"Remove",self.remove)
        if n:button(row,"Trace",lambda:self.trace(id_)).setToolTip("Show every direct connection · Ctrl+T")
        row.addStretch()
        if self.route:
            button(col,"Locate on full map",lambda:self.locate(id_))
        if edge:
            if edge.get("notes"): text_label(col,edge["notes"],"body")
            for pdf in edge.get("pdfs",[]):
                self.item(col,pdf["title"],lambda a=pdf:self.open_pdf(a))
            for key in ("from","to"):
                i=edge[key]
                self.item(col,key.upper()+"   "+self.nodes[i]["name"],lambda j=i:self.select(j))
        else:
            if n["notes"]:
                note=QPlainTextEdit(n["notes"])
                note.setReadOnly(True)
                note.setMinimumHeight(160)
                note.setMaximumHeight(285)
                col.addWidget(note)
            if n["pdfs"] or n["urls"]:
                text_label(col,"Sources","section")
                for url in n["urls"]:
                    address=QUrl(url['url'])
                    if address.scheme() in ("https","http"):
                        label=url.get("text","Open source")
                        self.item(col,"Web  ·  "+(address.host() if label=="Open source" else label),lambda u=address:QDesktopServices.openUrl(u))
                for pdf in n["pdfs"]:
                    self.item(col,pdf["title"],lambda a=pdf:self.open_pdf(a))
            if n["count"]:
                text_label(col,"Connections","section")
            for e in self.edges.values():
                if id_ not in (e["from"],e["to"]):continue
                other=e["to"] if id_==e["from"] else e["from"]
                direction="→ " if id_==e["from"] else "← "
                self.item(col,direction+e["label"]+"\n"+self.nodes[other]["name"],lambda j=other:self.select(j),e)
        col.addStretch()

    def open_pdf(self,pdf):
        href=pdf["href"]
        name=self.attachments.get(href,{}).get("path") or href
        full=(ROOT/name).resolve()
        if not full.is_relative_to(ROOT) or full.suffix.lower()!=".pdf" or not full.is_file():
            QMessageBox.warning(self,"Missing PDF","No local copy is available for this reference.")
        else:
            url=QUrl.fromLocalFile(str(full))
            if pdf.get("page"):url.setFragment("page="+str(pdf["page"]))
            if not QDesktopServices.openUrl(url):
                QMessageBox.warning(self,"PDF viewer",str(full))

    def locate(self,id_):
        self.routes.setCurrentIndex(0)
        self.select(id_)

    def trace(self,id_):
        self.active=id_
        if self.routes.currentText()=="Trace card":
            self.show_route("Trace card")
        else:
            self.routes.setCurrentText("Trace card")

    def move_card(self,id_,x,y):
        if self.route and self.route.get("trace"):
            self.route["points"][id_][:2]=[x,y]
            self.board.reflow()
            return
        data=copy.deepcopy(self.data)
        if self.route:
            data["routes"][self.routes.currentText()]["points"][id_][:2]=[x,y]
        else:
            next(c for c in data["cards"] if c["id"]==id_).update(x=x,y=y)
        self.commit(data,id_)

    def edit_current(self):
        if self.active in self.nodes:self.edit_card(self.nodes[self.active])
        elif self.active in self.edges:self.edit_edge(self.edges[self.active])

    def dialog(self,title):
        dialog=QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumWidth(550)
        layout=QFormLayout(dialog)
        actions=QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        actions.rejected.connect(dialog.reject)
        return dialog,layout,actions

    def edit_card(self,card):
        center=self.board.mapToScene(self.board.viewport().rect().center())
        fresh=card is None
        n=copy.deepcopy(card) if card else dict(id=uuid4().hex,name="",kind="Note",caption="",notes="",urls=[],pdfs=[],width=208,height=166,x=center.x()-104,y=center.y()-83)
        if fresh:
            while any(abs(t['x']-n['x'])<226 and abs(t['y']-n['y'])<185 for t in self.nodes.values()):
                n['y']-=194
        dlg,form,actions=self.dialog("New card" if fresh else "Edit card")
        name=QLineEdit(n["name"])
        caption=QLineEdit(n["caption"])
        kind=QComboBox()
        kind.addItems(KINDS)
        kind.setCurrentText(n["kind"])
        notes=QPlainTextEdit(n["notes"])
        urls=QPlainTextEdit("\n".join(k["url"] for k in n["urls"]))
        urls.setPlaceholderText("One web address per line")
        urls.setMaximumHeight(58)
        files=QListWidget()
        files.addItems([s["title"] for s in n["pdfs"]])
        files.setMaximumHeight(72)
        for k,v in [("Title",name),("Type",kind),("Caption",caption),("Notes",notes),("Web links",urls),("PDFs",files)]:form.addRow(k,v)
        buttons=QHBoxLayout()
        form.addRow("",buttons)
        def attach():
            paths,_=QFileDialog.getOpenFileNames(dlg,"Attach PDF copies",str(ROOT),"PDF (*.pdf)")
            for path in paths:
                n["pdfs"].append(dict(title=Path(path).name,local_file=path))
                files.addItem(Path(path).name)
        def detach():
            index=files.currentRow()
            if index>=0:
                files.takeItem(index)
                n["pdfs"].pop(index)
        button(buttons,"Attach PDFs…",attach)
        button(buttons,"Detach selected",detach)
        form.addRow(actions)
        def accept():
            title=name.text().strip()
            if not title or any(t["name"].casefold()==title.casefold() and t["id"]!=n["id"] for t in self.nodes.values()):
                QMessageBox.warning(dlg,"Card title","Enter a unique title.")
                return
            sources=[s.strip() for s in urls.toPlainText().splitlines() if s.strip()]
            if any(QUrl(u).scheme() not in ("https","http") or not QUrl(u).host() for u in sources):
                QMessageBox.warning(dlg,"Web links","Use a full http or https address.")
                return
            for ref in n["pdfs"]:
                if "local_file" not in ref:continue
                try:
                    content=Path(ref["local_file"]).read_bytes()
                    if b"%PDF-" not in content[:1024]:raise ValueError("Invalid PDF")
                    rel="evidence/"+hashlib.sha256(content).hexdigest()+".pdf"
                    if not (ROOT/rel).exists():
                        tmp=ROOT/(rel+".tmp")
                        tmp.write_bytes(content)
                        os.replace(tmp,ROOT/rel)
                    ref.update(href=rel)
                    del ref["local_file"]
                except (OSError,ValueError) as e:
                    QMessageBox.critical(dlg,"Attachment",str(e))
                    return
            n.update(name=title,caption=caption.text(),kind=kind.currentText(),notes=notes.toPlainText(),
                     urls=[{"text":"Open source","url":u} for u in sources])
            if card and title!=card["name"]:
                for k in ("party","portrait","person_badge","portrait_url"):n.pop(k,None)
            data=copy.deepcopy(self.data)
            if fresh:data["cards"].append(n)
            else:data["cards"][self.data["cards"].index(card)]=n
            if self.commit(data,n["id"]):
                if fresh:self.board.focus_id(n["id"],True)
                dlg.accept()
        actions.accepted.connect(accept)
        dlg.exec()

    def edit_edge(self,edge):
        dlg,form,actions=self.dialog("Edit connection" if edge else "New connection")
        source=choice(self.nodes.values(),edge["from"] if edge else self.active)
        target=choice(self.nodes.values(),edge["to"] if edge else None)
        label=QLineEdit(edge["label"] if edge else "")
        form.addRow("From",source)
        form.addRow("To",target)
        form.addRow("Label",label)
        form.addRow(actions)
        def save():
            a,b=(widget.itemData(widget.findText(widget.currentText())) for widget in (source,target))
            if not a or not b or a==b or not label.text().strip():
                QMessageBox.warning(dlg,"Connection","Select two different cards and enter a label.")
                return
            new=dict(edge) if edge else dict(id=uuid4().hex,start=False,end=True,style="connection-group")
            new.update({"from":a,"to":b,"label":label.text().strip()})
            if edge and edge.get("pdfs") and any(new[k]!=edge[k] for k in ("from","to","label")):
                new.update(gap=True,notes="Edited connection. Recheck the original evidence before relying on it.\n"+edge.get("notes",""))
            data=copy.deepcopy(self.data)
            if edge:data["connections"][self.data["connections"].index(edge)]=new
            else:data["connections"].append(new)
            if self.commit(data,new["id"]):
                self.board.focus_id(new["id"],True)
                dlg.accept()
        actions.accepted.connect(save)
        dlg.exec()

    def remove(self):
        i=self.active
        prompt=f"Remove this card and {self.nodes[i]['count']} connections?" if i in self.nodes else "Remove this connection?"
        if QMessageBox.question(self,"Remove from working map",prompt,QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:return
        data=copy.deepcopy(self.data)
        data["cards"]=[n for n in data["cards"] if n["id"]!=i]
        data["connections"]=[e for e in data["connections"] if i not in (e["id"],e["from"],e["to"])]
        self.commit(data,None)

    def pack(self):
        from PySide6.QtCore import QProcess,QStandardPaths
        desktop=Path(QStandardPaths.writableLocation(QStandardPaths.DesktopLocation))
        target=str(desktop/"Legal Map.zip")
        if self.portable:
            target,_=QFileDialog.getSaveFileName(self,"Save standalone ZIP",str(desktop/"Legal Map - edited.zip"),"ZIP archive (*.zip)")
            if not target:return
        self.pack_action.setEnabled(False)
        self.statusBar().showMessage("Packaging and verifying the saved map…")
        p=self.zip_process=QProcess(self)
        def finish(code,*args):
            self.pack_action.setEnabled(True)
            if code:
                message=bytes(p.readAllStandardError()).decode("utf-8","replace").strip() or p.errorString()
                self.statusBar().showMessage("ZIP update failed.")
                QMessageBox.warning(self,"ZIP update failed",message)
            else:
                self.statusBar().showMessage("Saved "+target,15000)
        p.finished.connect(finish)
        p.errorOccurred.connect(lambda err:finish(1) if err==QProcess.FailedToStart else None)
        p.start(str(Path(sys.executable).with_name("python.exe")),["-B","-X","utf8",str(ROOT/"pack_map.py"),target])

    def closeEvent(self,event):
        if not self.pack_action.isEnabled():
            self.statusBar().showMessage("ZIP export in progress. Close after verification.")
            event.ignore()
        else:super().closeEvent(event)

    def export(self):
        from export_diagram import export_diagram
        name,_=QFileDialog.getSaveFileName(self,"Export editable diagram",str(ROOT/"PRISON FOR MONEY.drawio"),"draw.io (*.drawio)")
        if not name:return
        try:
            export_diagram(self.data,Path(name),self.attachments)
        except Exception as e:
            QMessageBox.critical(self,"Export failed",str(e))
            return
        self.statusBar().showMessage("Saved "+name,5500)

STYLE="""
QMainWindow, QDialog, QMenu, QWidget#panel {background:#162230;color:#e8f1fb}
QWidget {font-family: 'Inter','Segoe UI';font-size:14px;color:#e8f1fb}
QFrame#row {background:#1f3041;border-radius:7px}
QLabel#section {font-weight:600;color:#80d3ff}
QLabel#title {font-size:22px;font-weight:600}
QLabel#muted {color:#b0c4d8}
QPushButton, QComboBox {background:#263b50;border:1px solid #425971;padding:7px 11px;border-radius:6px}
QPushButton:hover, QMenu::item:selected {background:#385b76}
QPushButton#accent {background:#89d6f7;color:#0b2231;font-weight:600}
QLineEdit,QPlainTextEdit,QListWidget,QAbstractItemView {background:#101822;border:1px solid #354e63;padding:7px;border-radius:6px;selection-background-color:#386083}
QComboBox QLineEdit {padding:0}
QScrollArea {border:0}
QSplitter::handle {width:6px}
QMenu::item {padding:8px 20px}
"""

def trace_route(data,root):
    links=[e for e in data["connections"] if root in (e["from"],e["to"])]
    peers={}
    for e in links:
        key=e["to"] if root==e["from"] else e["from"]
        peers.setdefault(key,[]).append(e["label"])
    points={root:[0,0,f"{len(links)} direct connections"]}
    caps={n["id"]:n.get("caption","") for n in data["cards"]}
    for side,keys in enumerate((list(peers)[::2],list(peers)[1::2])):
        for i,k in enumerate(keys):
            label=" · ".join(peers[k])
            caption=(caps[k] if len(caps[k])<=44 else "") if len(links)<=6 and len(label)<=19 else label
            points[k]=[(2*side-1)*430,(i-(len(keys)-1)/2)*158,caption]
    return dict(points=points,links=[e["id"] for e in links],trace=True)

def slice_route(data,route):
    nodes={n["id"]:n for n in data["cards"]}
    points=route["points"]
    tiles=route.get('tiles',{})
    def enrich(k):
        t=dict(tiles.get(k,{}))
        if t.get("gov") in nodes:
            g=nodes[t["gov"]]
            t.update(party=g.get("party",""),portrait=g.get("portrait",""),governor=g["name"].replace("Sarah Huckabee Sanders","Sarah H. Sanders"))
        return t
    return dict(title=data["title"],origin=data.get("origin",""),sectors=route.get("sectors",[]),
        cards=[dict(nodes[k],x=x,y=y,width=244 if tiles else 224,height=122,caption=cap,tile=enrich(k),name=route.get('short',{}).get(k,nodes[k]["name"]))
               for k,(x,y,cap) in points.items() if k in nodes],
        connections=[dict(e,inspector_link=False,visible_label=not tiles and (not route.get('trace',False) or (len(route["links"])<=6 and len(e["label"])<=19)))
              for e in data["connections"] if e["id"] in route["links"] and e["from"] in points and e["to"] in points])

def run():
    app=QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    lock=QLockFile(str(ROOT/"working.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None,"Legal map","The working map is already open or its directory is locked.")
        return 1
    try:
        window=Window()
        window.showMaximized()
        window.raise_()
        window.activateWindow()
        if "--check-display" in sys.argv:
            QTimer.singleShot(1200,lambda:window.grab().save(str(ROOT/"ruston"/"visible-window.png")))
        return app.exec()
    except Exception as e:
        QMessageBox.critical(None,"Cannot open Legal map",str(e))
        return 1
    finally:
        lock.unlock()

if __name__=="__main__":
    sys.exit(run())

