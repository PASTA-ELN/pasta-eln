from common import *
from pasta_eln.ui.form.form import Form
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import QMenu
import hashlib
def ctx(d,label):
  """right click on the image, click entry label; returns entries"""
  out=[]
  def poll():
    m=QApplication.activePopupWidget()
    if isinstance(m,QMenu):
      out.extend(a.text() for a in m.actions() if not a.isSeparator())
      a=next((a for a in m.actions() if a.text()==label),None)
      if a: QTest.mouseClick(m,Qt.LeftButton,Qt.NoModifier,m.actionGeometry(a).center())
      else: m.close()
    else: QTimer.singleShot(50,poll)
  t=d.imageL.parentWidget(); QTimer.singleShot(100,poll)
  c=t.rect().center(); QApplication.sendEvent(t,QContextMenuEvent(QContextMenuEvent.Mouse,c,t.mapToGlobal(c))); return out
def st(n): return db('select type,image from main where name=?',(n,))[0]
def main():
  comm,w,D=setupX() if os.environ.get('X') else setup(); auto()
  f=lambda: {p.name for p in DATA.rglob('*_PastaExport*')}
  for dt,n in [('measurement','simple.csv'),('measurement','simple.png'),('-','example.tif')]:
    table(w,dt,comm,n)
    def h(d):
      labs=ctx(d,'nothing'); print(n,labs); settle()
      for l in (labs if not os.environ.get('X') else [x for x in labs if x[:4] in ('Save','Hide','Crop','Open')]):
        CALLS.clear(); d.textEdit_comment.setPlainText('UNSAVED EDIT'); s0=st(n); f0=f(); sh=db('select show from branches where id=?',(nid(n),))
        ctx(d,l); r=dlg(3500); wait(lambda: 'type' in d.doc,10); s1=st(n)
        print('  ',l,'| calls',[(c[0],str(c[1])[-60:]) for c in CALLS],'| type',s0[0],'->',s1[0],'img changed',s0[1]!=s1[1],'| form shows new', d.doc.get('image')==s1[1],d.doc['type'],'| files',f()-f0,'| show',sh,db('select show from branches where id=?',(nid(n),)),'| dialogs',[(t,x[:70],x[-130:]) for t,x in r],'| comment kept',d.textEdit_comment.toPlainText()=='UNSAVED EDIT')
      d.reject()
    on_modal(h,Form); click(D.editButton); wait(ms=500)
  finish(comm,w)
if __name__=='__main__': main()
