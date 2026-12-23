from prep import *
from PySide6.QtWidgets import QInputDialog
def main():
  comm,w=start2([prop(S,'.thick','5')]); t=auto(keep=('QInputDialog',)); a=rec(S)
  def f(d):
    print('advanced visible',d.advancedSection.isVisibleTo(d)); more(d,'Show advanced'); print('advanced visible',d.advancedSection.isVisibleTo(d))
    more(d,'Add key-value'); more(d,'Add key-value'); more(d,'Add key-value')
    typ(d.keyLabels[0],'color'); typ(d.values[0],'red'); typ(d.keyLabels[1],'chemistry'); typ(d.values[1],'overwrite'); typ(d.keyLabels[2],''); typ(d.values[2],'nokey')
    more(d,'Show all fields'); wait(ms=600); save(d)
  opened(comm,{'id':S},f,2500); wait(ms=300); print(diff(a,rec(S))); print(CALLS); CALLS.clear()
  print('--- key rename by clicking label'); a=rec(S)
  def f(d):
    l=next(l for l in d.findChildren(QLabel) if l.text()=='thick')
    def g(q): print('dialog',q.labelText()[:80]); q.setTextValue('thickness'); q.accept()
    on_modal(g,QInputDialog); click(l); wait(ms=900); print('form open',d.isVisible())
    if d.isVisible(): click(d.cancelBtn)
  opened(comm,{'id':S},f,3000); wait(ms=400); print('rename result',diff(a,rec(S)))
  print('--- cancel rename'); a=rec(S)
  def f(d):
    l=next((l for l in d.findChildren(QLabel) if l.text() in('thick','thickness')))
    on_modal(lambda q:q.reject(),QInputDialog); click(l); wait(ms=900); print('open',d.isVisible()); click(d.cancelBtn)
  opened(comm,{'id':S},f,3000); print(diff(a,rec(S)))
  print('--- section toggle, PURL link')
  def f(d):
    from pasta_eln.ui.form.form_section import FormSection
    for s in d.findChildren(FormSection):
      v0=s.contentWidget.isVisibleTo(s); click(s.toggle); v1=s.contentWidget.isVisibleTo(s); print(s.title,v0,v1)
    if not el(d,'geometry.height').isVisibleTo(d): click(next(s for s in d.findChildren(FormSection) if s.title=='geometry').toggle)
    wait(ms=200)
    l=next(l for l in d.findChildren(QLabel) if 'height' in l.text()); print(l.text(),l.geometry(),l.sizeHint()); shot(d,'form_link'); n=len(CALLS)
    d.children()
    for x in range(1,l.sizeHint().width()+4,2):
      QTest.mouseMove(l,QPoint(x,l.height()//2)); click(l,QPoint(x,l.height()//2))
    print('openUrl calls',[c for c in CALLS[n:]])
    # control: a plain QLabel with same text
    from PySide6.QtWidgets import QLabel as Q
    q=Q(l.text()); q.setOpenExternalLinks(True); q.setTextInteractionFlags(Qt.LinksAccessibleByMouse); hit=[]; q.linkActivated.connect(hit.append); q.setOpenExternalLinks(False); q.show(); wait(ms=100)
    for x in range(1,q.width(),2): QTest.mouseMove(q,QPoint(x,q.height()//2)); click(q,QPoint(x,q.height()//2))
    print('control QLabel hits',len(hit)); q.close(); click(d.cancelBtn)
  opened(comm,{'id':S},f,2500)
  finish(comm,w)
if __name__=='__main__': main()
