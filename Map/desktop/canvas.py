"""Native map view. Signals carry stable snapshot IDs; the owner handles persistence."""
from html import escape
from math import hypot
from router import routes
from pathlib import Path
from PySide6.QtGui import QPixmap
PARTIES={"Republican":"#ff777f","Democratic":"#66adff","Independent":"#c9aeeb"}
def portrait(record):
    root=Path(__file__).resolve().parent
    path=(root/record.get("portrait","")).resolve()
    if path.is_relative_to(root) and path.is_file() and path.suffix.lower() in (".png",".jpg",".jpeg"):
        return QPixmap(str(path))
    return QPixmap()

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF, QTextLayout, QTextOption
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPathItem, QGraphicsScene, QGraphicsView

ACCENTS = {"Note": "#8ab8ff", "Person": "#f8bd88", "Event": "#c1a7ff",
           "Organization": "#66d8cd", "Evidence": "#ecda87"}


def font(size, strong=False):
    face = QFont()
    face.setFamilies(["Inter", "Segoe UI"])
    face.setPixelSize(size)
    if strong:
        face.setWeight(QFont.Weight.DemiBold)
    return face


def wrap(text, face, width):
    layout = QTextLayout(text, face)
    options = QTextOption()
    options.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(options)
    layout.beginLayout()
    y = 0
    while True:
        line = layout.createLine()
        if not line.isValid():
            break
        line.setLineWidth(width)
        line.setPosition(QPointF(0, y))
        y += line.height()
    layout.endLayout()
    return layout, y


class Card(QGraphicsItem):
    def __init__(self, record):
        super().__init__()
        self.key = record["id"]
        self.kind = record.get("kind", "Note")
        self.accent = QColor(ACCENTS.get(self.kind, "#8ab8ff"))
        self.attachments = len(record.get("pdfs", []))
        self.inner = QRectF(0, 0, record.get("width", 208), record.get("height", 166))
        self.name = record["name"]
        self.tile=record.get("tile")
        if self.tile:
            self.face=portrait(self.tile)
            self.tint=QColor(self.tile["tint"])
        self.person=self.kind=='Person' or record.get('person_badge',False)
        if self.person:
            self.party=record.get("party","")
            self.photo=portrait(record)
            self.accent=QColor(PARTIES.get(self.party,"#abbaca"))
        description = record.get("caption", "")
        self.links = []
        self.focus = self.neighbor = False
        self.setPos(record["x"], record["y"])
        self.setZValue(1)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setAcceptHoverEvents(True)
        self.setToolTip(escape(self.name) + "<br>" + escape(description))
        # Keep the original footprint even for long names. The inspector holds the full text.
        width = self.inner.width() - 24
        for size in (16, 15, 14, 13, 12):
            self.heading, self.title_height = wrap(self.name, font(size, True), width-(61 if self.person else 0))
            self.caption, self.caption_height = wrap(description, font(max(12, size-2)), width)
            if self.person:
                if max(65,self.title_height+33)+self.caption_height<=self.inner.height()-12:break
            elif self.title_height + self.caption_height <= self.inner.height()-44:
                break

    def boundingRect(self):
        return self.inner.adjusted(-3, -3, 3, 3)

    def paint(self, painter, option, widget=None):
        hot = self.focus or self.isUnderMouse()
        if self.tile:
            t=self.tile
            painter.setPen(QPen(self.tint,3.8 if hot else 2))
            painter.setBrush(QColor("#20384a" if hot else "#162939"))
            painter.drawRoundedRect(self.inner,16,16)
            painter.setPen(QColor("#f6f9fc"))
            painter.setFont(font(23,True))
            painter.drawText(QPointF(15,30),t['state'])
            painter.setPen(self.tint)
            painter.setFont(font(15,True))
            painter.drawText(QPointF(15,54),t['role'])
            if t.get('governor'):
                box=QRectF(16,69,39,39)
                if not self.face.isNull():
                    painter.setRenderHint(QPainter.SmoothPixmapTransform)
                    painter.drawPixmap(box,self.face,QRectF(self.face.rect()))
                color=QColor(PARTIES.get(t.get('party'),'#abbaca'))
                painter.setPen(QPen(color,2.4));painter.setBrush(Qt.NoBrush)
                painter.drawRect(box)
                painter.setPen(QColor("#f6f9fc"))
                painter.setFont(font(15,True))
                painter.drawText(QPointF(66,84),QFontMetricsF(font(15,True)).elidedText(t['governor'],Qt.ElideRight,169))
                painter.setFont(font(12,True));painter.setPen(color)
                painter.drawText(QPointF(66,103),t.get('party','').upper())
            else:
                painter.setFont(font(16))
                painter.drawText(QPointF(15,91),"8 state profiles")
            return
        outline = self.accent if self.person or hot or self.neighbor else QColor("#425366")
        painter.setPen(QPen(outline, 3.8 if hot else 2.6 if self.person else 1.4))
        painter.setBrush(QColor("#253c52" if hot else "#1b2939"))
        painter.drawRoundedRect(self.inner, 10, 10)
        if self.person:
            painter.setClipRect(self.inner.adjusted(6,5,-6,-5))
            box=QRectF(10,9,53,53)
            painter.save()
            path=QPainterPath()
            path.addRoundedRect(box,7,7)
            painter.setClipPath(path)
            if self.photo.isNull():
                painter.fillRect(box,QColor("#35475a"))
                painter.setFont(font(17,True))
                painter.setPen(self.accent)
                painter.drawText(box,Qt.AlignCenter,"".join(x[0] for x in self.name.split(" · ")[0].split()[:2]))
            else:
                painter.setRenderHint(QPainter.SmoothPixmapTransform)
                painter.drawPixmap(box,self.photo,QRectF(self.photo.rect()))
            painter.restore()
            painter.setFont(font(11,True))
            painter.setPen(self.accent)
            painter.drawText(QPointF(73,20),self.party.upper() or self.kind.upper())
            painter.setPen(QColor("#f1f6fc"))
            self.heading.draw(painter,QPointF(73,24))
            painter.setPen(QColor("#bfcede"))
            self.caption.draw(painter,QPointF(11,max(67,self.title_height+30)))
            return
        painter.setBrush(self.accent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(0, 12, 4, self.inner.height()-24), 2, 2)
        painter.setFont(font(11, True))
        painter.setPen(self.accent)
        header = QRectF(12, 8, self.inner.width()-24, 17)
        painter.drawText(header, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         self.kind.upper())
        if self.attachments:
            painter.setPen(QColor("#b9c9da"))
            painter.drawText(header, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f"{self.attachments} PDF" + ("s" if self.attachments > 1 else ""))
        painter.setClipRect(self.inner.adjusted(8, 8, -8, -8))
        painter.setPen(QColor("#f1f6fc"))
        self.heading.draw(painter, QPointF(12, 31))
        painter.setPen(QColor("#bfcede"))
        self.caption.draw(painter, QPointF(12, 36 + self.title_height))


class Link(QGraphicsPathItem):
    def __init__(self, record, source, target):
        super().__init__()
        self.key = record["id"]
        self.source = source
        self.target = target
        self.label = record.get("label", "")
        self.start = record.get("start", False)
        self.reference = record.get("inspector_link",False)
        self.gap = record.get("gap",False)
        self.visible_label = record.get("visible_label",False)
        self.end = record.get("end", True)
        self.active = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setToolTip("<br>".join(escape(s) for s in (source.name, self.label, target.name)))
        self.setPen(QPen(QColor("#57708a"), 15))  # generous hit area
        source.links.append(self)
        target.links.append(self)
        self.route()

    def route(self):
        a, b = (c.inner.translated(c.pos()) for c in (self.source, self.target))
        delta = b.center() - a.center()
        length = hypot(delta.x(), delta.y())
        if a.intersects(b) or length < 1:
            path = QPainterPath(QPointF(a.right(), a.center().y()))
            path.cubicTo(a.right()+72, a.top()-40, b.center().x(), b.top()-72,
                         b.center().x(), b.top()-3)
        else:
            unit = delta / length
            def boundary(rect):
                return min(rect.width()/max(2*abs(unit.x()), 1e-6),
                           rect.height()/max(2*abs(unit.y()), 1e-6))
            pad = 1
            path = QPainterPath(a.center()+unit*(boundary(a)+pad))
            path.lineTo(b.center()-unit*(boundary(b)+pad))
        self.setPath(path)

    def paint(self, painter, option, widget=None):
        hot = self.active or self.isUnderMouse()
        color = QColor("#98e4ff" if hot else "#76b7cf")
        if self.gap:color=QColor("#ffbd77")
        scale=max(0.01,abs(painter.worldTransform().m11()))
        weight=max(3.8,2.4/scale) if hot else max(2.5,1.25/scale)
        pen=QPen(color,weight,Qt.DashLine if self.gap else Qt.SolidLine)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        path = self.path()
        painter.drawPath(path)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        for enabled, fraction in ((self.start, 0.), (self.end, 1.)):
            if enabled:
                tip = path.pointAtPercent(fraction)
                delta = path.pointAtPercent(0.00001 if fraction==0 else 0.99999) - tip
                length = hypot(delta.x(), delta.y())
                if length:
                    unit = delta / length
                    size=min(max(13,4.5/scale),path.length()*0.4)
                    base = tip + unit*size
                    normal = QPointF(-unit.y(),unit.x())*(size*0.44)
                    painter.drawPolygon(QPolygonF([tip, base+normal, base-normal]))


class Board(QGraphicsView):
    picked = Signal(str)
    drilled = Signal(str)
    moved = Signal(str, float, float)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setBackgroundBrush(QColor("#101822"))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setMouseTracking(True)
        self.nodes = {}
        self.edges = {}
        self.current = None
        self.drag = None
        self.hovered = None

    def reset(self, data):
        self.sectors=data.get("sectors",[])
        middle = self.mapToScene(self.viewport().rect().center())
        self.drag = self.hovered = None
        # Break reciprocal Python references before Qt destroys the scene items.
        for card in self.nodes.values():
            card.links.clear()
        self.nodes.clear()
        self.edges.clear()
        self.scene().clear()
        for row in data["cards"]:
            card = Card(row)
            self.nodes[card.key] = card
            self.scene().addItem(card)
        for row in data["connections"]:
            link = Link(row,self.nodes[row["from"]],self.nodes[row["to"]])
            self.edges[link.key] = link
            self.scene().addItem(link)
        self.reflow()
        self.setSceneRect(self.scene().itemsBoundingRect().adjusted(-30000,-30000,30000,30000))
        self.centerOn(middle)
        self.focus_id(self.current, center=False)

    def reflow(self):
        paths=routes({k:(v.x(),v.y(),v.inner.width(),v.inner.height()) for k,v in self.nodes.items()},
                     [(k,e.source.key,e.target.key) for k,e in self.edges.items()])
        for k,e in self.edges.items():
            if k in paths:
                p=QPainterPath(QPointF(*paths[k][0]))
                for point in paths[k][1:]: p.lineTo(QPointF(*point))
                e.setPath(p)
            else:
                e.route()

    def focus_id(self, id, center=True):
        item = self.nodes.get(id) or self.edges.get(id)
        self.current = id if item else None
        if isinstance(item, Card):
            incident = set(item.links)
        else:
            incident = {item} if item else set()
        near = {node for link in incident for node in (link.source,link.target)}
        for link in self.edges.values():
            link.active = link in incident
            link.setVisible(True)
            link.setZValue(0 if link.active else -1)
            link.setOpacity(1 if link.active or not item or link.visible_label else 0.70)
        for card in self.nodes.values():
            card.focus = card is item
            card.neighbor = card in near
            card.setZValue(3 if card.focus else 2 if card.neighbor else 1)
        if item and center:
            if isinstance(item, Card):
                self.zoom(max(1, 0.9/self.transform().m11()))
                self.centerOn(item)
            else:
                bounds = item.source.sceneBoundingRect().united(item.target.sceneBoundingRect()).united(item.boundingRect())
                self.fitInView(bounds.adjusted(-50,-50,50,50), Qt.AspectRatioMode.KeepAspectRatio)
                if self.transform().m11()>1:
                    self.resetTransform()
                    self.centerOn(bounds.center())
        self.viewport().update()

    def fit_all(self):
        if self.nodes:
            bounds = self.scene().itemsBoundingRect().adjusted(-75,-75,75,75)
            self.fitInView(bounds,Qt.AspectRatioMode.KeepAspectRatio)

    def zoom(self, factor):
        scale = self.transform().m11()
        target = min(3.5, max(0.04, factor*scale))
        self.scale(target/scale,target/scale)

    def wheelEvent(self, event):
        anchor = self.transformationAnchor()
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.zoom(1.17**(event.angleDelta().y()/120))
        self.setTransformationAnchor(anchor)
        event.accept()

    def mousePressEvent(self, event):
        pt = event.position().toPoint()
        item = self.itemAt(pt)
        if event.button()==Qt.MouseButton.LeftButton and isinstance(item,(Card,Link)):
            self.focus_id(item.key, center=False)
            self.drag = (item, self.mapToScene(pt), item.pos())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self,event):
        item=self.itemAt(event.position().toPoint())
        if isinstance(item,Card):
            self.drag=None
            self.drilled.emit(item.key)
            event.accept()
        else:super().mouseDoubleClickEvent(event)

    def drawBackground(self,painter,rect):
        super().drawBackground(painter,rect)
        for group in getattr(self,'sectors',[]):
            box=QRectF(*group['rect'])
            if not rect.intersects(box):continue
            painter.setBrush(QColor("#142334"))
            painter.setPen(QPen(QColor("#38506a"),2))
            painter.drawRoundedRect(box,28,28)
            painter.setFont(font(32,True));painter.setPen(QColor(group['tint']))
            painter.drawText(QPointF(box.x()+24,box.y()+42),group['title'])

    def mouseMoveEvent(self, event):
        pt = event.position().toPoint()
        if self.drag:
            item, start, origin = self.drag
            if isinstance(item,Card):
                delta = self.mapToScene(pt)-start
                if item.pos()!=origin or delta.manhattanLength()*self.transform().m11()>=4:
                    item.setPos(origin+delta)
                    for edge in item.links:
                        edge.route()
            event.accept()
            return
        item = self.itemAt(pt)
        key = item.key if isinstance(item, Link) else None
        if key != self.hovered:
            self.hovered = key
            self.viewport().update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        if self.drag and event.button()==Qt.MouseButton.LeftButton:
            item, _, origin = self.drag
            self.drag = None
            key, final = item.key, item.pos()
            event.accept()
            if final != origin:
                self.moved.emit(key, final.x(), final.y())
            self.picked.emit(key)
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        self.hovered = None
        self.viewport().update()
        super().leaveEvent(event)

    def drawForeground(self,painter,rect):
        painter.save()
        painter.setFont(font(14,True))
        for e in self.edges.values():
            if not e.visible_label:continue
            c=e.path().pointAtPercent(.5)
            w=QFontMetricsF(painter.font()).horizontalAdvance(e.label)+12
            box=QRectF(c.x()-w/2,c.y()-12,w,24)
            painter.fillRect(box,QColor("#101822"))
            painter.setPen(QColor("#efaf72" if e.gap else "#c2deef"))
            painter.drawText(box,Qt.AlignCenter,e.label)
        painter.restore()
        link = self.edges.get(self.hovered) or self.edges.get(self.current)
        if link and link.visible_label:return
        if link is None or not link.label:
            return
        # Display one legible edge caption, even at overview scale.
        center = self.mapFromScene(link.path().pointAtPercent(.5))
        viewport = self.viewport().rect()
        if not viewport.contains(center):
            return
        painter.save()
        painter.resetTransform()
        face = font(13, True)
        metrics = QFontMetricsF(face)
        text = metrics.elidedText(link.label,Qt.TextElideMode.ElideRight,viewport.width()-44)
        width = metrics.horizontalAdvance(text)+24
        x = min(viewport.width()-width-8,max(8,center.x()-width/2))
        box = QRectF(x,max(4,center.y()-36),width,29)
        painter.setBrush(QColor("#19374b"))
        painter.setPen(QColor("#80d3ff"))
        painter.drawRoundedRect(box,7,7)
        painter.setFont(face)
        painter.setPen(QColor("#f1f6fc"))
        painter.drawText(box,Qt.AlignmentFlag.AlignCenter,text)
        painter.restore()
