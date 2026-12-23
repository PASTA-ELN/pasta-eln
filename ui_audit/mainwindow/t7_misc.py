from common import *
from common import _T
import json
from PySide6.QtGui import QClipboard
def main():
  comm,w=start(); store=[]
  w.activateWindow()
  for t in ['Website','Changelog']: trig(w,t); print(t, CALLS[-1])
  for t in ['Shortcuts','About']:
    def h(d):
      store.append((d.windowTitle(), d.messageText[:60])); click(d.copyButton); store.append(('clip==msg', app.clipboard().text()==d.messageText)); shot(d,'mainwindow_'+t); click(d.okButton)
    on_modal(h, MessageDialog); trig(w,t); settle(); print(store[-2:])
  # check db through key and menu
  def hc(d): print('hc', d.windowTitle(), d.messageText[:80]) if not d.messageText.startswith('{') else None; store.append((d.windowTitle(), list(json.loads(d.messageText)), [len(v) for v in json.loads(d.messageText).values()])); shot(d,'mainwindow_checkdb'); QTest.keyClick(d, Qt.Key_Return)
  n=len(store); on_modal(hc, MessageDialog); trig(w,'Verify database'); wait(lambda: len(store)>n); settle(); print(store[-1], 'wait', comm.waitDialog.isVisible())
  n=len(store); on_modal(hc, MessageDialog, 6); w.activateWindow(); settle(); QTest.keyClick(w, Qt.Key_Question, Qt.ControlModifier); wait(ms=2500); print('Ctrl+?', store[n:])
  # restart
  w.activateWindow(); settle(); QTest.keyClick(w, Qt.Key_F9); settle(); print('F9', CALLS[-1]); trig(w,'Restart application'); print('restart', CALLS[-1])
  _T.clear()
  # screenshot by menu, F12, F12 in modal form
  png=TMP/'pasta-eln-current-window.png'
  for how in ('menu','F12'):
    png.unlink(missing_ok=True); msg(store); trig(w,'Capture window screenshot') if how=='menu' else (w.activateWindow(), settle(), QTest.keyClick(w, Qt.Key_F12)); wait(ms=900); print(how, store[-1], png.exists() and png.stat().st_size)
  from pasta_eln.ui.form.form import Form
  png.unlink(missing_ok=True)
  def hf(f): msg(store); QTest.keyClick(f, Qt.Key_F12); wait(ms=900); print('F12 in form', store[-1], png.exists()); f.reject()
  w.activateWindow(); settle(); on_modal(hf, Form); click(w.sidebar.newProjectBtn); settle()
  # dialogs opened
  from pasta_eln.ui.config.main import Configuration
  from pasta_eln.ui.data_hierarchy.editor import SchemeEditor
  from pasta_eln.ui.definitions.editor import Editor
  from pasta_eln.ui.repositories.upload_gui import UploadGUI
  for t,c,k in [('Configuration',Configuration,(Qt.Key_0,Qt.ControlModifier)),('Item type editor',SchemeEditor,(Qt.Key_F8,Qt.NoModifier)),('Definitions editor',Editor,None),('Upload project to repository',UploadGUI,None)]:
    for how in ('menu','key'):
      if how=='key' and not k: continue
      seen=[]; on_modal(lambda d:(seen.append((type(d).__name__, d.windowTitle())), d.reject()), c); trig(w,t) if how=='menu' else (w.activateWindow(), settle(), QTest.keyClick(w,*k)); settle(); print(t, how, seen)
  finish(comm,w)
if __name__=='__main__': main()
