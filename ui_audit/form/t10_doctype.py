from lib import *
def main():
  comm,w=start(); t=auto()
  def change(i,name):
    a=rec(i)
    def f(d):
      more(d,'Show advanced'); c=d.docTypeComboBox; print(' choices',[c.itemText(k) for k in range(c.count())],'current',c.currentText()); c.setFocus()
      k=c.findText(name); QTest.keyClick(c,Qt.Key_Home); [QTest.keyClick(c,Qt.Key_Down) for _ in range(k)]; typ(el(d,'name'),el(d,'name').text()+'x'); save(d)
    opened(comm,{'id':i},f,1200); wait(ms=300); print('  ',diff(a,rec(i)))
  print('### sample->Extensions'); change(S,'Extensions')
  print('### ext->_UNIDENTIFIED_'); change(S,'_UNIDENTIFIED_')
  print('### csv->Samples'); change(M,'Samples')
  D=nid('Sensor'); print('### no change'); change(D,'- no change -')
  print('### links'); X=nid('simple.png'); a=rec(X)
  def f(d):
    for k in ('.sample','.workflow/procedure','.device'):
      c=el(d,k); print(k,[c.itemText(i) for i in range(c.count())],'->',c.currentText()); c.setFocus(); QTest.keyClick(c,Qt.Key_End)
    save(d)
  opened(comm,{'id':X},f); wait(ms=300); print(diff(a,rec(X))); a=rec(X)
  def f(d): print('reopen',[el(d,k).currentText() for k in ('.sample','.workflow/procedure','.device')]); c=el(d,'.device'); c.setFocus(); QTest.keyClick(c,Qt.Key_Home); print(c.currentText()); save(d)
  opened(comm,{'id':X},f); wait(ms=300); print(diff(a,rec(X)))
  finish(comm,w)
if __name__=='__main__': main()
