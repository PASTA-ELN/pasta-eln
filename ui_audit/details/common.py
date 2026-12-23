from harness import *
from pasta_eln.ui.details.details import Details
from pasta_eln.ui.details.context import DetailContext, DetailOrigin
from pasta_eln.backend_worker.worker import Task
from PySide6.QtWidgets import QDialog, QTreeView, QTableView, QLabel, QPushButton
from PySide6.QtCore import QModelIndex
REP=[]
def nid(name): return db('SELECT id FROM main WHERE name=?',(name,))[0][0]
def setup():
  comm,w=start(); comm.backendThread.worker.beSendTaskReport.connect(lambda *a: REP.append((a[0].name,a[1],len(a[2]))))
  return comm,w,w.body.detailsW
def texts(m,pre=''):
  out=[]
  for a in m.actions():
    if a.isSeparator(): continue
    if a.menu(): out+=texts(a.menu(),a.text()+'>')
    else: out.append(pre+a.text()+('' if a.isEnabled() else ' [disabled]'))
  return out
def entries(m): m.aboutToShow.emit(); return texts(m)
def pick(m,text,build=True):
  """trigger like a click; search submenus"""
  if build: m.aboutToShow.emit()
  for a in m.actions():
    if a.menu():
      if pick(a.menu(),text,False): return True
    elif a.text()==text: a.trigger(); return True
  assert not build, f'{text} not in {texts(m)}'
  return False
def body(w): return w.body.tabWidget
def table(w,docType,comm,name=None):
  """open list through menu Common Lists, click name"""
  if name is None: return
  pick(w.viewMenu, comm.docTypesTitles[docType]['title'] if docType in comm.docTypesTitles else '&Unidentified', False); settle()
  t=body(w).currentWidget(); t.refresh() if False else None
  wait(lambda: t.table.model() is not None and t.table.model().rowCount()>0); settle()
  m=t.table.model(); 
  src=nid(name)
  row=next(r for r in range(m.rowCount()) if m.documentIds[r]==src)
  col=next(c for c in range(m.columnCount()) if not t.table.isColumnHidden(c))
  click_cell(t.table,m.index(row,col)); wait(lambda: w.body.detailsW.data.get('id')==src); settle(); return t
def treeIdx(tree,docID,stackpart='',parent=QModelIndex()):
  m=tree.model()
  for r in range(m.rowCount(parent)):
    i=m.index(r,0,parent); d=i.data(Qt.UserRole+1)
    if d['hierStack'].split('/')[-1]==docID and stackpart in d['hierStack']: return i
    if (x:=treeIdx(tree,docID,stackpart,i)) is not None: return x
def tree(w,comm,docID,stackpart=''):
  """open project (home) and click item"""
  p=body(w).widget(0)
  if body(w).currentIndex()!=0: body(w).setCurrentIndex(0); settle()
  if p.tree is None or treeIdx(p.tree,docID,stackpart) is None: return None
  p.tree.expandAll(); settle(); i=treeIdx(p.tree,docID,stackpart); p.tree.scrollTo(i)
  click(p.tree.viewport(), p.tree.visualRect(i).center()-QPoint(0,0)); 
  wait(lambda: w.body.detailsW.data.get('id')==docID); settle(); return i
DLG=[]; _T=[]
def auto():
  """close every MessageDialog/QMessageBox that opens by its OK, record in DLG"""
  from pasta_eln.ui.message_dialog import MessageDialog
  t=QTimer(app); _T.append(t)
  def f():
    d=QApplication.activeModalWidget()
    if isinstance(d,MessageDialog):
      DLG.append((d.windowTitle(),' | '.join(l.text() for l in d.findChildren(QLabel) if l.text())[:500])); d.okButton.click()
  t.timeout.connect(f); t.start(150)
def dlg(ms=1500):
  wait(ms=ms); r=list(DLG); DLG.clear(); return r
def setupX():
  """like setup, but with the extractor recipes registered, as Update add-on list / installation does"""
  import harness
  from pasta_eln import configuration_file
  from pasta_eln.addons import updateAddOnList
  comm,w=start(); close_app(comm,w); print('addon', str(updateAddOnList('research'))[:80])
  comm,w=open_app(); comm.backendThread.worker.beSendTaskReport.connect(lambda *a: REP.append((a[0].name,a[1],len(a[2]))))
  return comm,w,w.body.detailsW
