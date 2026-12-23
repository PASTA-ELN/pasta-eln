from harness import *
from PySide6.QtGui import QAction
from pasta_eln.ui.message_dialog import MessageDialog
from PySide6.QtWidgets import QLabel, QMenu, QDialog
def findact(w, text):
  """menu action currently reachable from the menu bar"""
  def rec(m):
    for a in m.actions():
      if a.menu(): yield from rec(a.menu())
      elif not a.isSeparator(): yield a
  return next(a for a in rec(w.menuBar()) if text == a.text().replace('&',''))
def allacts(w):
  def rec(m, p):
    for a in m.actions():
      if a.menu(): yield from rec(a.menu(), p+[a.text()])
      elif not a.isSeparator(): yield ' > '.join(p+[a.text()]), a.shortcut().toString(), a.isEnabled()
  return list(rec(w.menuBar(), []))
def openmenus(w):
  for a in w.menuBar().actions(): a.menu().aboutToShow.emit()
def trig(w, text):
  openmenus(w); a = findact(w, text); 
  if not a.isEnabled(): print('  DISABLED', text); return False
  a.trigger(); return True
def cards(w):
  from pasta_eln.ui.sidebar.project_card import ProjectCard
  L = w.sidebar.projectListL
  return [L.itemAt(i).widget() for i in range(L.count()) if isinstance(L.itemAt(i).widget(), ProjectCard)]
def cardinfo(w): return [(c.project['name'], bool(c.property('highlight'))) for c in cards(w)]
def tabs(w): t=w.body.tabWidget; return [(t.tabText(i), t.isTabVisible(i)) for i in range(t.count())], t.tabText(t.currentIndex())
def msg(store, click_ok=True):
  def h(d):
    store.append((d.windowTitle(), getattr(d,'messageText',''))); 
    click(d.okButton)
  on_modal(h, MessageDialog, 40)
_T=[]
def msg(store):
  """close and record every MessageDialog from now on (one watcher per process)"""
  if _T: _T[0].store=store; return
  t=QTimer(); t.store=store; _T.append(t); seen=[]
  def tick():
    d=app.activeModalWidget()
    if not isinstance(d, MessageDialog) or not d.isVisible(): return
    if d not in seen: seen.append(d); t.store.append((d.windowTitle(), getattr(d,'messageText','')))
    click(d.okButton)
  t.timeout.connect(tick); t.start(200)
