from harness import *
from PySide6.QtWidgets import QDialog, QLineEdit, QComboBox, QPushButton, QLabel
import json
S='s-3c5233963f794b2e9201b202829e9276'
P='x-bd839f12a5df460f964765a2e82003c3'
M='m-734cc588055b4a949303439b02ba734c'
def nid(name): return db('SELECT id FROM main WHERE name=?',(name,))[0][0]
def rec(i):
  cols=[c[1] for c in db('pragma table_info(main)')]
  r={'main.'+k:v for k,v in zip(cols, (db('SELECT * FROM main WHERE id=?',(i,)) or [[]])[0]) if k not in ('dateModified','client')}
  for b in db('SELECT * FROM branches WHERE id=? ORDER BY idx',(i,)): r[f'branch{b[1]}']=b[2:]
  r['tags']=sorted(t[0] for t in db('SELECT tag FROM tags WHERE id=?',(i,)))
  r['qr']=sorted(t[0] for t in db('SELECT qrCode FROM qrCodes WHERE id=?',(i,)))
  for k,v,u in db('SELECT key,value,unit FROM properties WHERE id=?',(i,)): r['p:'+k]=(v,u)
  return r
def diff(a,b): return {k:(str(a.get(k))[:150],str(b.get(k))[:150]) for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)}
def opened(comm, doc, fn, ms=700):
  from pasta_eln.ui.form.form import Form
  out=[]
  def h(d): out.append(fn(d))
  on_modal(h, Form); comm.formDoc.emit(doc); wait(ms=ms)
  assert out, 'form handler did not run'
  return out[0]
def el(d,key):
  i=[k for k,_ in d.allUserElements].index(key)
  return getattr(d,'textEdit_'+key) if key in('comment','content') else getattr(d,f'key_{i}')
def keys(d): return [k for k,_ in d.allUserElements]
def typ(w,text):
  w.setFocus(); w.selectAll(); QTest.keyClick(w,Qt.Key_Delete); QTest.keyClicks(w,text)
def btn(d,text,n=0): return [b for b in d.findChildren(QPushButton) if b.text()==text and b.isVisibleTo(d)][n]
def more(d,text): menu(btn(d,'More').menu(),text)
def auto(keep=()):
  """record and dismiss every message box/dialog which is not a Form"""
  t=QTimer(app)
  def poll():
    d=app.activeModalWidget()
    if d is not None and type(d).__name__ not in ('Form',)+tuple(keep):
      txt=d.text() if callable(getattr(d,'text',None)) else ' '.join(l.text() for l in d.findChildren(QLabel))
      CALLS.append(('AUTO '+type(d).__name__,(d.windowTitle(),txt))); d.close()
  t.timeout.connect(poll); t.start(150); return t
def save(d): click(d.saveBtn)
