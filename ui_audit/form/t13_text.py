from lib import *
from PySide6.QtWidgets import QMenu
def main():
  comm,w=start(); t=auto(); a=rec(S)
  (HOME/'addons').mkdir(exist_ok=True)
  pg=comm.configuration['projectGroups'][comm.projectGroup]; pg['addOns']['form']={'form_auto':'fake'}; comm.addOnPath=str(HOME/'addons'); (HOME/'addons'/'form_auto.py').write_text('def main(comm,doc,widget,parameter={}):\n  return "REPLY "+str(doc.get("comment"))\n')
  W=nid('procedure.md')
  def f(d):
    p=btn(d,'Preview',0); print('previews',len([b for b in d.findChildren(QPushButton) if b.text()=='Preview']))
    for i,key in enumerate(('comment','content')):
      e=el(d,key); s=getattr(d,'textShow_'+key); bar=getattr(d,'buttonBarW_'+key)
      p=btn(d,'Preview',i); click(p); print(key,'preview',s.isVisible(),'bar',bar.isVisible(),p.isChecked())
      for name in ('bold','italic','ul','ol','H1','H2','H3'):
        e.setPlainText(''); click(next(b for b in bar.findChildren(QPushButton) if b.text()==name)); print(' ',name,repr(e.toPlainText()),'->',repr(s.toPlainText()),s.toHtml().count('font-weight:700'),s.toHtml().count('font-style:italic'))
      e.setPlainText('one two three'); c=e.textCursor(); c.setPosition(4); c.setPosition(7,c.MoveMode.KeepAnchor); e.setTextCursor(c); click(next(b for b in bar.findChildren(QPushButton) if b.text()=='bold')); print('  bold with "two" selected ->',repr(e.toPlainText()))
      click(p); print('  hidden again',s.isVisible(),bar.isVisible())
    el(d,'comment').setPlainText('typed'); el(d,'content').setPlainText('CONTENT')
    click(btn(d,'Auto',0)); print('auto comment:',repr(el(d,'comment').toPlainText())); c0=el(d,'comment').toPlainText(); click(btn(d,'Auto',1)); print('auto next to content: content',repr(el(d,'content').toPlainText()),'| comment changed',el(d,'comment').toPlainText()!=c0)
    click(d.cancelBtn)
  opened(comm,{'id':W},f,2500)
  print('### text editor')
  def f(d):
    e=el(d,'comment')
    for start_ in ('L1','L2','L3'):
      for k,n in ((Qt.Key_Up,'up'),(Qt.Key_Down,'down')):
        e.setPlainText('L1\nL2\nL3'); c=e.textCursor(); c.setPosition(e.toPlainText().index(start_)+1); e.setTextCursor(c); e.setFocus(); QTest.keyClick(e,k,Qt.AltModifier); print(' alt',n,'on',start_,repr(e.toPlainText()))
    e.setPlainText('L1\nL2\nL3\nL4'); c=e.textCursor(); c.setPosition(4); c.setPosition(7,c.MoveMode.KeepAnchor); e.setTextCursor(c); QTest.keyClick(e,Qt.Key_Up,Qt.AltModifier); print(' up on L2-L3 selected',repr(e.toPlainText()))
    e.setPlainText('a mesurement here'); wait(ms=100)
    from PySide6.QtGui import QContextMenuEvent
    cu=e.textCursor(); cu.setPosition(5); pos=e.cursorRect(cu).center(); got=[]
    def pop():
      m=app.activePopupWidget()
      if m is None: return
      sm=[x for x in m.actions() if x.menu()]; print(' ctx',[x.text() for x in m.actions()]); got.append(1)
      for x in sm:
        if x.text()=='Spelling suggestions': ac=x.menu().actions(); print('  sugg',[y.text() for y in ac]); ac[0].trigger()
      m.close()
    t.stop(); QTimer.singleShot(200,pop); app.sendEvent(e.viewport(),QContextMenuEvent(QContextMenuEvent.Mouse,pos,e.viewport().mapToGlobal(pos))); wait(ms=100); print(' after',repr(e.toPlainText()),got); t.start(150)
    print(' underlined',[ (r.start,r.length) for r in e.document().firstBlock().layout().formats()])
    click(d.cancelBtn)
  opened(comm,{'id':S},f,2500)
  finish(comm,w)
if __name__=='__main__': main()
