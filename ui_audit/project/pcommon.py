from harness import *
import pasta_eln.ui.project.project_tree_view as ptv
from PySide6.QtCore import QMimeData, QUrl, QPointF, QEvent, QModelIndex
from PySide6.QtGui import QDropEvent, QDragEnterEvent, QDragMoveEvent
from PySide6.QtWidgets import QMenu, QAbstractItemView, QDialog, QInputDialog, QPushButton
from pasta_eln.ui.form.form import Form
R = Qt.ItemDataRole.UserRole+1
def proj(w): return w.body.tabWidget.widget(0)
def tree(w): return proj(w).tree
def items(w):
  "all (depth, name, meta, index) of the tree"
  m=tree(w).model(); out=[]
  def rec(p,d):
    for r in range(m.rowCount(p)):
      i=m.index(r,0,p); out.append((d,i.data(),i.data(R),i)); rec(i,d+1)
  rec(QModelIndex(),0); return out
def find(w,name,nth=0): return [i for i in items(w) if i[1]==name][nth][3]
def show(w,t=''):
  print('--TREE',t)
  for d,n,m,i in items(w): print('  '*d+f' {n} row{i.row()} child{m["childNum"]} gui{m["gui"]}')
def did(name): return db('SELECT id FROM main WHERE name=?',(name,))[0][0]
def br(name): return db('SELECT child,path,show,stack FROM branches JOIN main USING(id) WHERE name=? ORDER BY idx',(name,))
def dbtree(t=''):
  print('--DB',t); names=dict(db('SELECT id,name FROM main'))
  for s,c,p,sh in sorted(db('SELECT stack,child,path,show FROM branches'), key=lambda r:[(0,) if False else x for x in r[0].split('/')]):
    print('  ','/'.join(names.get(i,i)[:28] for i in s.split('/')),'|',c,'|',p,'|',sh, '' if p=='*' or '://' in p or (DATA/p).exists() else '<<<< NOT ON DISK')
def check():
  "consistency: branch paths exist; path under parent path; show length; children unique"
  bad=[]
  rows=db('SELECT id,stack,child,path,show FROM branches'); byid={}
  for i,s,c,p,sh in rows: byid[s]=p
  names=dict(db('SELECT id,name FROM main'))
  for i,s,c,p,sh in rows:
    if p!='*' and '://' not in p and not (DATA/p).exists(): bad.append(('missing on disk',names[i],p))
    if len(sh)!=len(s.split('/')): bad.append(('show length',names[i],sh,len(s.split('/'))))
    par='/'.join(s.split('/')[:-1])
    if par and par not in byid: bad.append(('parent stack missing',names[i],s))
    elif par and p!='*' and not p.startswith('CommonFiles') and str(Path(p).parent)!=byid[par]: bad.append(('path not in parent',names[i],p,byid[par]))
  for f in DATA.rglob('*'):
    if f.is_dir() and '.' not in f.name and f.name!='CommonFiles' and str(f.relative_to(DATA)) not in byid.values() and 'trash_' not in str(f): bad.append(('dir not in db',str(f.relative_to(DATA))))
  return bad or 'consistent'
def popup(text, sub=None):
  "queue: when the next QMenu popup opens, trigger the entry (and submenu entry) by name; records the entries"
  end=time.time()+10
  def poll():
    m=QApplication.activePopupWidget()
    if isinstance(m,QMenu):
      LAST[:]=[(a.text(),a.isEnabled()) for a in m.actions()]
      if text is None: m.close(); return
      a=next(a for a in m.actions() if a.text()==text)
      if sub: LAST2[:]=[x.text() for x in a.menu().actions()]; a=next(x for x in a.menu().actions() if x.text()==sub)
      if not a.isEnabled(): print('DISABLED',text); m.close(); return
      # deferred trigger like QMenu: close then trigger
      m.close(); a.trigger()
    elif time.time()<end: QTimer.singleShot(50,poll)
    else: print('NO POPUP')
  QTimer.singleShot(50,poll)
LAST=[]; LAST2=[]
def context(w,name,text,sub=None,nth=0):
  t=tree(w); i=find(w,name,nth); t.scrollTo(i); wait(ms=100); p=t.visualRect(i).center()
  popup(text,sub)
  from PySide6.QtGui import QContextMenuEvent
  QApplication.sendEvent(t.viewport(), QContextMenuEvent(QContextMenuEvent.Reason.Mouse,p,t.viewport().mapToGlobal(p)))
  settle(); wait(ms=300)
def header(w,btn,text): menu(getattr(proj(w),btn).menu(),text); settle(); wait(ms=300)
def btn(d,text): return next(b for b in d.findChildren(QPushButton) if b.text()==text)
def nameField(d):
  idx=[k for k,_ in d.allUserElements].index('name'); return getattr(d,f'key_{idx}')
def save_as(name):
  def h(d):
    print('  form opened, name field:',nameField(d).text())
    f=nameField(d); f.selectAll(); QTest.keyClicks(f,name); btn(d,'Save').click()
  on_modal(h,Form)
def cancel_form():
  def h(d):
    print('  form opened, name field:',nameField(d).text()); 
    from PySide6.QtWidgets import QMessageBox
    if d.comm.configuration['GUI']['autosave']=='Yes': answer(QMessageBox.StandardButton.No)
    btn(d,'Cancel').click()
  on_modal(h,Form)
def reopen(w,comm):
  "switch to another tab and back"
  w.body.tabWidget.setCurrentIndex(3); settle(); w.body.tabWidget.setCurrentIndex(0); settle()
def restart(comm,w): close_app(comm,w); r=open_app(); wait(ms=500); return r
def drop(w,name,paths,nth=0,where=None):
  "external drop: OS sends enter, move, drop to the viewport"
  t=tree(w)
  if where is None: i=find(w,name,nth); t.scrollTo(i); wait(ms=100); p=t.visualRect(i).center()
  else: p=where
  md=QMimeData(); md.setUrls([QUrl.fromLocalFile(str(x)) for x in paths])
  acts=Qt.DropAction.CopyAction|Qt.DropAction.MoveAction
  e=QDragEnterEvent(p,acts,md,Qt.LeftButton,Qt.NoModifier); QApplication.sendEvent(t.viewport(),e)
  e=QDragMoveEvent(p,acts,md,Qt.LeftButton,Qt.NoModifier); QApplication.sendEvent(t.viewport(),e)
  e2=QDropEvent(QPointF(p),acts,md,Qt.LeftButton,Qt.NoModifier); QApplication.sendEvent(t.viewport(),e2)
  return e2
def drag(w,src,dst,pos='on',nth=0,dnth=0):
  "real drag: press, move, QDrag.exec runs its own loop, release. pos: on / above / below"
  t=tree(w); vp=t.viewport(); win=w.windowHandle()
  si=find(w,src,nth); di=find(w,dst,dnth)
  rs=t.visualRect(si); rd=t.visualRect(di)
  if not (vp.rect().contains(rs.center()) and vp.rect().contains(rd.center())): print('  !! not both visible')
  a=rs.topLeft()+QPoint(30,12)
  b={'on':rd.center(),'above':QPoint(rd.center().x(),rd.top()+1),'below':QPoint(rd.center().x(),rd.bottom())}[pos]
  g=lambda p: vp.mapTo(w,p)
  seq=[]
  steps=[g(a+QPoint(15,15)),g(a+QPoint(30,20)),g(b+QPoint(-5,0)),g(b),g(b)]
  QTest.mouseMove(win,g(a)); QTest.mousePress(win,Qt.LeftButton,Qt.NoModifier,g(a))
  # all timers up front: the first move blocks inside QDrag.exec
  for k,p in enumerate(steps): QTimer.singleShot(80*(k+1),lambda p=p: QTest.mouseMove(win,p))
  QTimer.singleShot(80*(len(steps)+2),lambda: (QTest.mouseRelease(win,Qt.LeftButton,Qt.NoModifier,g(b)), seq.append(1)))
  wait(lambda: bool(seq),10); settle(); wait(ms=300)
def order(w): return [(d,n) for d,n,m,i in items(w)]
def pp(o): return ' / '.join('>'*d+n[:26] for d,n in o)
def scenario(w,comm,label,*a,**k):
  "drag, then compare GUI, reopened GUI, and DB/disk"
  before=order(w); print('\n==',label); nE=len(ERRORS)
  drag(w,*a,**k); g=order(w); reopen(w,comm); r=order(w)
  print('  gui   :',pp(g) if g!=before else 'UNCHANGED')
  if r!=g: print('  REOPEN DIFFERS:',pp(r))
  print('  check :',check(), '| new errors', ERRORS[nE:])
  return g,r
def names(w): return [n for d,n in order(w)]
def hide(w,name):
  "user way: select in tree, Details > Actions > Hide item"
  click(tree(w).viewport(),tree(w).visualRect(find(w,name)).topLeft()+QPoint(60,12)); settle(); wait(ms=300)
  menu(w.body.detailsW.actionsMenu,'Hide item'); settle(); wait(ms=300)
from pasta_eln.ui.message_dialog import MessageDialog
autoT=QTimer()
def _close():
  d=QApplication.activeModalWidget()
  if isinstance(d,(MessageDialog,QMessageBox)) and not getattr(d,'_seen',False):
    d._seen=True
    from PySide6.QtWidgets import QLabel
    print('  MSG:',d.windowTitle(),'|',(d.text() if isinstance(d,QMessageBox) else ' '.join(x.text() for x in d.findChildren(QLabel)))[:300]); d.accept()
def auto(): "acknowledge every report / message"; autoT.timeout.connect(_close); autoT.start(100)
REPORTS=[]
def watch(comm): comm.backendThread.worker.beSendTaskReport.connect(lambda t,r,i,p: REPORTS.append((t.name,r[:300])), Qt.ConnectionType.QueuedConnection)
def reported(f,timeout=40):
  "run f, wait for its task report and its acknowledgement"
  n=len(REPORTS); f(); wait(lambda: len(REPORTS)>n,timeout); wait(ms=600); print('  REPORT',REPORTS[n:])
