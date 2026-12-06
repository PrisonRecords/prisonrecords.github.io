import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QTableWidget,QTableWidgetItem,QLineEdit,QLabel,QHeaderView,QAbstractItemView,QPushButton
class Register(QDialog):
    def __init__(self,owner,root):
        super().__init__(owner)
        self.resize(920,640)
        self.setWindowTitle("Texas  ·  Jefferson County check register")
        book=json.loads((root/"interstate/registers/ledger.json").read_text())
        layout=QVBoxLayout(self)
        title=QLabel("Jefferson County   →   LaSalle Corrections VI, LLC")
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addWidget(QLabel("Vendor 210314    •    Jan 2024 – Oct 2026    •    Issued checks only. Bank clearing is unknown."))
        q=QLineEdit()
        q.setPlaceholderText("Filter by check, invoice, amount or date")
        q.setClearButtonEnabled(True)
        layout.addWidget(q)
        table=QTableWidget(len(book["rows"]),5)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setHorizontalHeaderLabels(["Check date","Check no.","Invoice label","USD","Original page"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().hide()
        table.setStyleSheet("QTableWidget {background:#182737;color:#e7eff9;gridline-color:#384958;selection-background-color:#306587;} QHeaderView::section {background:#253c52;color:white;padding:6px;}")
        role=Qt.ItemDataRole.UserRole
        class Money(QTableWidgetItem):
            def __lt__(self,other):
                return self.data(role)["cents"]<other.data(role)["cents"]
        for i,r in enumerate(book["rows"]):
            info=book["pages"][str(r["page"])]
            for j,s in enumerate([r["date"],r["check"],r["invoice"],format(r["cents"]/100,",.2f"),str(info["original_page"])]):
                a=Money(s) if j==3 else QTableWidgetItem(s)
                a.setData(role,r)
                if j==3:a.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
                table.setItem(i,j,a)
        table.setSortingEnabled(True)
        table.sortItems(0,Qt.AscendingOrder)
        layout.addWidget(table)
        total=QLabel()
        layout.addWidget(total)
        button=QPushButton("Open the selected county register page")
        layout.addWidget(button)
        def filt(value):
            match=[]
            for i in range(table.rowCount()):
                keep=any(value.lower().replace(",","") in table.item(i,j).text().lower().replace(",","") for j in range(4))
                table.setRowHidden(i,not keep)
                if keep:match.append((i,table.item(i,0).data(role)))
            if match:table.selectRow(match[0][0])
            button.setEnabled(bool(match))
            total.setText(f"{len(match)} invoice lines   ·   {len(set(r['check'] for _,r in match))} checks represented   ·   ${sum(r['cents'] for _,r in match)/100:,.2f} on visible lines")
        def open_row(*_):
            i=table.currentRow()
            if i>=0 and not table.isRowHidden(i):
                r=table.item(i,0).data(role)
                owner.open_pdf({"href":"interstate/registers/row%d.pdf"%r["page"]})
        q.textChanged.connect(filt)
        table.cellDoubleClicked.connect(open_row)
        button.clicked.connect(open_row)
        filt("")
        self.table,self.filter,self.summary=table,q,total
