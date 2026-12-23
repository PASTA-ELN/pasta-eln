from harness import *
from PySide6.QtWidgets import *
from PySide6.QtWidgets import QLineEdit
from pasta_eln.ui.data_hierarchy.editor import SchemeEditor
from pasta_eln.ui.data_hierarchy.doc_type_edit import DocTypeEditor
def schema(dt): return db('SELECT class,idx,name,unit,mandatory,list FROM docTypeSchema WHERE docType=? ORDER BY class,CAST(idx AS INT)',(dt,))
def types(): return db('SELECT docType,title,icon,shortcut,view FROM docTypes')
def btn(d, text='', tip=''):
  c=[b for b in d.findChildren(QPushButton) if (text and b.text()==text) or (tip and b.toolTip()==tip)]
  assert c, f'no button {text}{tip}'; return c[0]
def opened(w, handler, text='Item type editor', cls=SchemeEditor):
  done=[]
  def h(d): handler(d); done.append(1)
  on_modal(h, cls); next(a for a in w.findChildren(QAction) if text in a.text()).trigger(); settle(); assert done, 'handler not run'
def sel(d, dt):
  """user selects an entry in the combobox via keyboard-free index change (activates same signal as a click)"""
  i=d.selectDocType.findData(dt); assert i>=0, dt
  d.selectDocType.setCurrentIndex(i); settle()
def tabs(d): return [d.tabW.tabText(k) for k in range(d.tabW.count())]
def tab(d, name): d.tabW.setCurrentIndex(tabs(d).index(name)); settle(); return d.tabW.currentWidget()
def row(t, name): return next(r for r in range(t.rowCount()) if t.item(r,0) and t.item(r,0).text()==name)
def names(t): return [t.item(r,0).text() if t.item(r,0) else None for r in range(t.rowCount())]
def dump(t): return [[t.item(r,c).text() if t.item(r,c) else None for c in range(t.columnCount())] for r in range(t.rowCount())]
def cell(t, r, c, text=None, key=Qt.Key_Return, clear=True):
  """double-click, type, commit by key"""
  ix=t.model().index(r,c); t.scrollTo(ix); p=t.visualRect(ix).center()
  QTest.mouseClick(t.viewport(),Qt.LeftButton,Qt.NoModifier,p); QTest.mouseDClick(t.viewport(),Qt.LeftButton,Qt.NoModifier,p); wait(ms=100)
  e=[x for x in t.viewport().findChildren(QWidget) if isinstance(x,(QLineEdit,QComboBox)) and x.isVisible()]
  if not e: return None
  e=e[-1]
  if text is not None:
    if isinstance(e,QComboBox): e.setCurrentIndex(e.findText(text)); assert e.currentText()==text, text
    else:
      if clear: e.selectAll(); QTest.keyClick(e,Qt.Key_Delete)
      QTest.keyClicks(e,text)
  if key: QTest.keyClick(e,key)
  wait(ms=150); return e
def cc(t,r,c): click_cell(t,t.model().index(r,c)); wait(ms=100)
def inp(text, ok=True):
  def h(d):
    CALLS.append(('QInputDialog',(d.labelText(),d.textValue())))
    le=d.findChild(QLineEdit); le.selectAll(); QTest.keyClicks(le,text)
    d.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok if ok else QDialogButtonBox.Cancel).click()
  on_modal(h, QInputDialog)
def dbltab(d,name):
  b=d.tabW.tabBar(); i=tabs(d).index(name); p=b.tabRect(i).center()
  QTest.mouseClick(b,Qt.LeftButton,Qt.NoModifier,p); QTest.mouseDClick(b,Qt.LeftButton,Qt.NoModifier,p); settle()
def clicktab(d,name):
  b=d.tabW.tabBar(); QTest.mouseClick(b,Qt.LeftButton,Qt.NoModifier,b.tabRect(tabs(d).index(name)).center()); settle()
def closetab(d,name):
  b=d.tabW.tabBar(); return b.tabButton(tabs(d).index(name),QTabBar.ButtonPosition.RightSide)
def run(cases):
  """one case per process: python script.py case"""
  comm,w=start(); n=sys.argv[1]
  try: cases[n](comm,w)
  except BaseException: import traceback; traceback.print_exc(file=sys.stdout)
  close_app(comm,w)
  print('ERR:', [' | '.join([l.strip() for l in e.strip().splitlines() if 'repo/pasta' in l][-2:]+[e.strip().splitlines()[-1]])[-420:] for e in ERRORS if 'Signal source' not in e])
  ERRORS.clear(); print('C:',CALLS); CALLS.clear(); sys.stdout.flush(); shutil.rmtree(RUN,ignore_errors=True); os._exit(0)
