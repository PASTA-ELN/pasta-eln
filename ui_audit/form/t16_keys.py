from lib import *
def main():
  comm,w=start(); t=auto()
  print('### Enter in name / property field')
  a=rec(S)
  def f(d): typ(el(d,'.chemistry'),'enter'); QTest.keyClick(el(d,'.chemistry'),Qt.Key_Return); wait(ms=200); print('open after Enter',d.isVisible()); d.isVisible() and click(d.cancelBtn)
  opened(comm,{'id':S},f); print(diff(a,rec(S)))
  def f(d): e=el(d,'comment'); e.setPlainText('x'); e.setFocus(); QTest.keyClick(e,Qt.Key_Return,Qt.ControlModifier); wait(ms=200); print('open after ctrl+enter in comment',d.isVisible()); d.isVisible() and click(d.cancelBtn)
  opened(comm,{'id':S},f); print(rec(S)['main.comment'])
  print('### filename indicator')
  def f(d):
    ind=next(l for l in d.findChildren(QLabel) if l.text()=='ℹ'); print(ind.isVisibleTo(d),end=' '); typ(el(d,'name'),'other.csv'); print(ind.isVisibleTo(d),ind.toolTip()); typ(el(d,'name'),'bad/na*me(1)'); print('validator',el(d,'name').text()); click(d.cancelBtn)
  opened(comm,{'id':M},f)
  F=nid('Data files')
  def f(d):
    ind=next(l for l in d.findChildren(QLabel) if l.text()=='ℹ'); print(ind.isVisibleTo(d),end=' '); typ(el(d,'name'),'Other name'); print('folder',ind.isVisibleTo(d),ind.toolTip()); click(d.cancelBtn)
  opened(comm,{'id':F},f)
  finish(comm,w)
if __name__=='__main__': main()
