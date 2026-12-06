from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QLabel,QLineEdit,QVBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QPushButton
class Compare(QDialog):
 def __init__(self,w):
  super().__init__(w)
  self.setWindowTitle('Compare states · Legal Map')
  self.resize(1120,700)
  v=QVBoxLayout(self)
  v.addWidget(QLabel('State profiles   /   Search names, dates, amounts and evidence notes. Double-click a row to inspect its sources.'))
  self.find=q=QLineEdit()
  q.setClearButtonEnabled(True)
  q.setPlaceholderText('Filter across states   ·   Try CoreCivic, trust, welfare or 2025')
  v.addWidget(q)
  self.table=t=QTableWidget(0,4)
  t.setHorizontalHeaderLabels(['State','Category','Name','Reported relationship or finding'])
  t.setColumnWidth(0,114)
  t.setColumnWidth(1,156)
  t.setColumnWidth(2,305)
  t.horizontalHeader().setStretchLastSection(True)
  t.verticalHeader().hide()
  t.setEditTriggers(QAbstractItemView.NoEditTriggers)
  t.setSelectionMode(QAbstractItemView.SingleSelection)
  t.setSelectionBehavior(QAbstractItemView.SelectRows)
  t.setStyleSheet("QTableWidget{background:#192a3b;color:#edf6ff;gridline-color:#355069;selection-background-color:#336789;}QHeaderView::section{background:#274258;color:white;padding:5px;}")
  v.addWidget(t)
  count=QLabel();v.addWidget(count)
  btn=QPushButton('Inspect selected record')
  v.addWidget(btn)
  if 'atlas-TX-accounts' in w.nodes:
   more=QPushButton('Open detailed ledger  ·  checks, invoices, vouchers and spending categories')
   v.addWidget(more)
   more.clicked.connect(lambda:Ledger(w,self).exec())
  role=Qt.UserRole
  def append(fields,obj):
   idx=t.rowCount();t.insertRow(idx)
   for j,val in enumerate(fields):
    cell=QTableWidgetItem(val)
    cell.setData(role,obj['id'])
    cell.setToolTip(val)
    t.setItem(idx,j,cell)
  for n in w.nodes.values():
   if n.get('topics'):
    append([n['profile'],'Profile',n['name'].split(' · ')[-1],n['caption']],n)
  for e in w.edges.values():
   if e.get('row'):
    state,kind,person=e['row']
    if person in w.nodes:
     append([state,kind,w.nodes[person]['name'],e['label']],e)
  t.setSortingEnabled(True)
  t.sortItems(0,Qt.AscendingOrder)
  t.resizeRowsToContents()
  def filt(txt):
   visible=[]
   for i in range(t.rowCount()):
    k=t.item(i,0).data(role)
    data=w.nodes.get(k) or w.edges[k]
    text=' '.join(t.item(i,j).text() for j in range(4))+' '+data.get('notes','')
    keep=all(term in text.lower() for term in txt.lower().split())
    t.setRowHidden(i,not keep)
    if keep:visible.append(i)
   if visible:t.selectRow(visible[0])
   btn.setEnabled(bool(visible))
   count.setText(f"{len(visible)} records   ·   Entries may describe the same money. Do not add across categories.")
  def inspect(*args):
   i=t.currentRow()
   if i<0 or t.isRowHidden(i):return
   k=t.item(i,0).data(role)
   self.accept()
   if k in w.edges:
    e=w.edges[k]
    w.trace(e['from'] if w.nodes[e['from']].get('topics') else e['to'])
   else:w.open_state(w.nodes[k]['profile'])
   w.select(k,False)
  t.cellDoubleClicked.connect(inspect)
  btn.clicked.connect(inspect)
  q.textChanged.connect(filt)
  filt('')

class Ledger(QDialog):
 def __init__(self,w,parent=None):
  import json
  from pathlib import Path
  from decimal import Decimal
  super().__init__(parent or w)
  self.setWindowTitle('Detailed ledger · Legal Map')
  self.resize(1240,720)
  v=QVBoxLayout(self)
  v.addWidget(QLabel('Selected entries   /   Open a row for the source. Amounts are in USD. Select a column heading to sort.'))
  v.addWidget(QLabel('Fiscal years in AR and GA · service months in AL · check dates in TX · ledger dates in FL. Entries can offset or repeat.'))
  self.find=q=QLineEdit()
  q.setClearButtonEnabled(True)
  q.setPlaceholderText('State code, vendor, period, account, amount or reference    ·    Try PF026 16770')
  v.addWidget(q)
  records=[json.loads(s) for s in (Path(__file__).parent/'ledger.jsonl').read_text('utf8').splitlines()]
  self.table=t=QTableWidget(len(records),7)
  t.setHorizontalHeaderLabels(['State','Period','Basis','Name on record','USD','Account','Details'])
  t.verticalHeader().hide()
  t.setEditTriggers(QAbstractItemView.NoEditTriggers)
  t.setSelectionBehavior(QAbstractItemView.SelectRows)
  t.setSelectionMode(QAbstractItemView.SingleSelection)
  t.setWordWrap(False)
  t.setStyleSheet("QTableWidget{background:#192a3b;color:#edf6ff;gridline-color:#355069;selection-background-color:#336789;}QHeaderView::section{background:#274258;color:white;padding:5px;}")
  for j,a in enumerate([65,105,145,225,150,190,280]):t.setColumnWidth(j,a)
  v.addWidget(t)
  self.count=QLabel()
  v.addWidget(self.count)
  desc=QLabel()
  desc.setWordWrap(True)
  desc.setTextFormat(Qt.PlainText)
  v.addWidget(desc)
  btn=QPushButton('Open source PDF')
  v.addWidget(btn)
  class Money(QTableWidgetItem):
   def __lt__(self,other):return self.data(Qt.UserRole)<other.data(Qt.UserRole)
  words=[]
  for i,r in enumerate(records):
   fields=[str(r[k]) for k in ['state','period','basis','name','usd','account','detail']]
   words.append(' '.join(fields).replace(',','').lower())
   for j,x in enumerate(fields):
    if j==4:
     c=Money(format(Decimal(x),',.2f'))
     c.setData(Qt.UserRole,int(Decimal(x)*100))
     c.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
    else:c=QTableWidgetItem(x)
    if j==0:c.setData(Qt.UserRole,i)
    c.setToolTip(x)
    t.setItem(i,j,c)
  t.setSortingEnabled(True)
  t.sortItems(1,Qt.DescendingOrder)
  def selected():
   return records[t.item(t.currentRow(),0).data(Qt.UserRole)]
  def caption(*a):
   if t.currentRow()>=0:
    r=selected()
    desc.setText('   ·   '.join([r['name'],r['account'],r['detail'],'Local PDF page '+str(r['page'])]))
  def visible(txt):
   terms=txt.replace(',','').lower().split()
   hits=[]
   for i in range(len(records)):
    keep=all(x in words[t.item(i,0).data(Qt.UserRole)] for x in terms)
    t.setRowHidden(i,not keep)
    if keep:hits.append(i)
   self.count.setText(str(len(hits))+' entries')
   btn.setEnabled(bool(hits))
   if hits:t.selectRow(hits[0]);caption()
   else:desc.clear()
  def openfile(*a):
   r=selected()
   w.open_pdf(dict(href=r['source'].removeprefix('Legal Map/'),page=r['page']))
  q.textChanged.connect(visible)
  btn.clicked.connect(openfile)
  t.cellDoubleClicked.connect(openfile)
  t.currentCellChanged.connect(caption)
  visible('')
