"""helpers for the config audit"""
from harness import *
import json
def conf(): 
  from pasta_eln.configuration_file import loadConfiguration
  return loadConfiguration()
def raw(): return json.loads((HOME/'.pastaELN.json').read_text())
def openConf(w, handler, tab='Interface'):
  """menu Other > Configuration, click on tab, run handler(dialog, tabWidget); reports if the handler ran"""
  from pasta_eln.ui.config.main import Configuration
  ran=[]
  def h(d):
    bar=d.tabW.tabBar(); i=[bar.tabText(k) for k in range(bar.count())].index(tab)
    if i!=bar.currentIndex(): click(bar, bar.tabRect(i).center())
    settle(); ran.append(d); handler(d, d.tabs.get(tab))
    settle()
    if d.isVisible(): print('  (dialog still open after handler, closing with X)'); d.close()
  on_modal(h, Configuration)
  next(a for a in w.findChildren(QAction) if a.text()=='&Configuration').trigger(); settle()
  assert ran
def btn(t, text):
  from PySide6.QtWidgets import QAbstractButton
  return next(b for b in t.findChildren(QAbstractButton) if b.text().replace('&','')==text or b.toolTip()==text)
def message(text='OK'):
  """close the next pasta MessageDialog, record its text"""
  from pasta_eln.ui.message_dialog import MessageDialog
  on_modal(lambda d:(CALLS.append(('MessageDialog',(d.messageText,))), click(d.okButton)), MessageDialog, timeout=5)
def msgs(): return [a[0][:200] for n,a in CALLS if n in('MessageDialog','QMessageBox')]
def newErr(n): return [e.strip().splitlines()[-1][:300] for e in ERRORS[n:]]
class Resp:
  def __init__(s, code=200, js=None, text=''): s.status_code=code; s._j=js; s.text=text or json.dumps(js); s.content=s.text.encode(); s.ok=code<400; s.headers={}; s.reason=''
  def json(s): 
    if s._j is None: raise ValueError('no json')
    return s._j
  def raise_for_status(s): pass
def recovery():
  """first saving of a secret shows the recovery key: copy it"""
  def h(d):
    b=next(b for b in d.buttons() if 'Copy' in b.text()); b.click(); wait(ms=50)
    print('  recovery key dialog; copied == key in keyring:', QApplication.clipboard().text() in MemKeyring.store.values())
  on_modal(h, QMessageBox)
