from harness import *
from PySide6.QtCore import QEvent, QItemSelectionModel
from PySide6.QtWidgets import QStyle, QStyleOptionViewItem, QDialog, QLineEdit, QPushButton
def tab(w,dt):
  "click tab of docType as the user; returns table"
  from pasta_eln.ui.table.table import TableView
  tw=w.findChildren(__import__('pasta_eln.ui.body.body',fromlist=['Body']).Body)[0].tabWidget
  for i in range(tw.count()):
    if isinstance(tw.widget(i),TableView) and tw.widget(i).docType.split('/')[0]==dt.split('/')[0]:
      click(tw.tabBar(), tw.tabBar().tabRect(i).center()); settle()
      if tw.currentIndex()!=i: print('tab click missed',dt); tw.setCurrentIndex(i); settle()
      return tw.widget(i)
def openProject(comm):
  pid=db("SELECT id FROM main WHERE type='x0'")[0][0]; comm.changeProject.emit(pid,''); settle(); return pid
SAMPLES=[('delta','10'),('alpha','9'),('charlie','200'),('bravo','30')]
def addSamples(comm,pid,samples=SAMPLES,typ='sample'):
  from pasta_eln.backend_worker.worker import Task
  for n,c in samples:
    comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[pid] if pid else [],'docType':typ,'doc':{'type':typ.split('/'),'name':n,'.chemistry':c,'tags':[],'comment':'c_'+n}})
  settle()
def names(t):
  m=t.table.model(); return [m.index(r,1).data() for r in range(m.rowCount())]
def row(t,n): return names(t).index(n)
def cell(t,n,c=1): return t.table.model().index(row(t,n),c)
def select(t,*ns):
  "ctrl click rows by name (column 1)"
  for k,n in enumerate(ns):
    QTest.mouseClick(t.table.viewport(),Qt.LeftButton,Qt.ControlModifier if k else Qt.NoModifier,t.table.visualRect(cell(t,n)).center()); wait(ms=100)
def checked(t):
  m=t.table.model(); return [m.index(r,1).data() for r in range(m.rowCount()) if m.index(r,0).data(Qt.ItemDataRole.CheckStateRole)==Qt.CheckState.Checked]
def selrows(t): return sorted(t.table.model().index(i.row(),1).data() for i in t.table.selectionModel().selectedRows())
def sortBy(t,title,times=1):
  h=t.table.horizontalHeader(); m=t.table.model()
  c=[m.headerData(i,Qt.Horizontal) for i in range(m.columnCount())].index(title)
  for _ in range(times): click(h.viewport(),QPoint(h.sectionViewportPosition(c)+h.sectionSize(c)//2,h.height()//2)); wait(ms=300)
def btn(d,text): return next(b for b in d.findChildren(QPushButton) if b.text()==text)
def go(samples=True,dt='sample'):
  comm,w=start(); pid=openProject(comm)
  if samples: addSamples(comm,pid)
  return comm,w,pid,tab(w,dt)
def msg(tag=''):
  from pasta_eln.ui.message_dialog import MessageDialog
  from PySide6.QtWidgets import QLabel
  on_modal(lambda d:(print('DIALOG',tag,d.windowTitle(),[l.text()[:500] for l in d.findChildren(QLabel)]),d.reject()),MessageDialog,25)

def goAddons(dt='sample',samples=True):
  comm,w=start(); close_app(comm,w)
  from pasta_eln.addons import updateAddOnList
  updateAddOnList('research'); comm,w=open_app(); pid=openProject(comm)
  if samples: addSamples(comm,pid)
  return comm,w,pid,tab(w,dt)
