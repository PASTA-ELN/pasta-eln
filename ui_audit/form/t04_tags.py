from lib import *
def tagLabels(d): return [d.tagsBarSubL.itemAt(i).widget() for i in range(d.tagsBarSubL.count())]
def main():
  comm,w=start(); t=auto(); a=rec(S)
  def f(d):
    print('choices',[d.otherChoices.itemText(i) for i in range(d.otherChoices.count())])
    c=d.otherChoices; c.setFocus(); QTest.keyClicks(c.lineEdit(),'fresh'); QTest.keyClick(c.lineEdit(),Qt.Key_Return); wait(ms=50)
    print('typed',[l.text() for l in tagLabels(d)],'form open',d.isVisible())
    c.setFocus(); c.showPopup(); v=c.view(); i=c.findText('TODO'); v.setCurrentIndex(c.model().index(i,0)); QTest.keyClick(v,Qt.Key_Return); wait(ms=200)
    print('selected',[l.text() for l in tagLabels(d)],'text left',repr(c.currentText()))
    QTest.keyClicks(c.lineEdit(),'fresh'); QTest.keyClick(c.lineEdit(),Qt.Key_Return); wait(ms=50); print('dup',[l.text() for l in tagLabels(d)])
    d.gradeChoices.setFocus(); [QTest.keyClick(d.gradeChoices,Qt.Key_Down) for _ in range(4)]; print('rating',d.gradeChoices.currentText()); save(d)
  opened(comm,{'id':S},f); wait(ms=300); print(diff(a,rec(S))); a=rec(S)
  def f(d):
    print('reopen rating',d.gradeChoices.currentText(),[l.text() for l in tagLabels(d)])
    click(next(l for l in tagLabels(d) if l.text()=='TODO')); d.gradeChoices.setFocus(); QTest.keyClick(d.gradeChoices,Qt.Key_Down); save(d)
  opened(comm,{'id':S},f); wait(ms=300); print('remove TODO, 5 stars',diff(a,rec(S))); a=rec(S)
  def f(d):
    d.gradeChoices.setFocus(); QTest.keyClick(d.gradeChoices,Qt.Key_Home); print('->',d.gradeChoices.currentText())
    c=d.otherChoices; c.setFocus(); QTest.keyClicks(c.lineEdit(),'pending'); save(d)
  opened(comm,{'id':S},f); wait(ms=300); print('rating none + typed tag "pending" without Enter, Save',diff(a,rec(S))); a=rec(S)
  def f(d):
    c=d.otherChoices; c.setFocus(); QTest.keyClicks(c.lineEdit(),'pending2'); QTest.keyClick(c.lineEdit(),Qt.Key_Tab); wait(ms=50); print('after tab',[l.text() for l in tagLabels(d)], repr(c.currentText())); click(d.cancelBtn)
  opened(comm,{'id':S},f); print('cancel',diff(a,rec(S)))
  finish(comm,w)
if __name__=='__main__': main()
