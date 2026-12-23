from prep import *
def setauto(v):
  import pasta_eln.configuration_file as c
def main():
  comm,w=start(); t=auto(); comm.configuration['GUI']['autosave']='Yes'; T=HOME/'.pastaELN.temp'
  def temp(): return json.loads(T.read_text()) if T.exists() else None
  SB=QMessageBox.StandardButton
  import lib; 
  def q(b):   # answer a message box within a form
    def h(m): CALLS.append(('box',(m.text()[:70],))); m.button(b).click()
    on_modal(h,QMessageBox)
  t.stop()
  def edits(d):
    typ(el(d,'.chemistry'),'XYZ'); el(d,'comment').selectAll(); QTest.keyClicks(el(d,'comment'),'unsaved comment'); typ(el(d,'geometry.width'),'33')
    c=d.otherChoices; c.setFocus(); QTest.keyClicks(c.lineEdit(),'newtag'); QTest.keyClick(c.lineEdit(),Qt.Key_Return); d.gradeChoices.setCurrentIndex(3)
    more(d,'Add key-value'); typ(d.keyLabels[0],'kk'); typ(d.values[0],'vv')
  a=rec(S)
  print('### cancel->Cancel keeps open; ->Yes stores')
  def f(d):
    edits(d); q(SB.Cancel); click(d.cancelBtn); print('open after Cancel',d.isVisible()); wait(ms=100); q(SB.Yes); click(d.cancelBtn); print('open after Yes',d.isVisible())
  opened(comm,{'id':S},f,1500); print(diff(a,rec(S)),temp())
  print('### restore Yes')
  def state(d): return {k:(el(d,k).toPlainText() if k=='comment' else el(d,k).text() if hasattr(el(d,k),'text') else el(d,k).currentText()) for k in keys(d) if k!='tags'}|{'tags':d.doc['tags'],'rating':d.gradeChoices.currentText(),'kv':[x.text() for x in d.values]}
  seen=[]
  def restore(b,doc,fn):
    from pasta_eln.ui.form.form import Form
    def box(m): CALLS.append(('box',(m.text()[:70],))); on_modal(lambda d:seen.append(fn(d)),Form); m.button(b).click()
    on_modal(box,QMessageBox); comm.formDoc.emit(doc); wait(ms=1000)
  restore(SB.Yes,{'id':S},lambda d:(print(state(d)),save(d))); print(diff(a,rec(S)),temp())
  print('### cancel No drops, even after timed autosave'); a=rec(S)
  def f(d): typ(el(d,'.chemistry'),'ZZZ'); d.checkThreadTimer.timeout.emit(); print('timer wrote',temp()); q(SB.No); click(d.cancelBtn)
  opened(comm,{'id':S},f,1200); print(diff(a,rec(S)),'left in temp',temp())
  print('### restore No'); 
  if temp(): restore(SB.No,{'id':S},lambda d:(print(state(d)),q(SB.No),click(d.cancelBtn))); print(temp())
  print('### Escape'); 
  def f(d): typ(el(d,'.chemistry'),'ESC'); d.setFocus(); QTest.keyClick(d,Qt.Key_Escape); print('open after escape',d.isVisible(),temp())
  opened(comm,{'id':S},f,1200)
  print('### new item content offered to other type')
  def f(d): typ(el(d,'name'),'half sample'); QTest.keyClicks(el(d,'comment'),'half'); q(SB.Yes); click(d.cancelBtn)
  opened(comm,{'type':['sample'],'_projectID':P},f,1200); print(temp())
  restore(SB.Yes,{'type':['measurement'],'_projectID':P},lambda d:(print('measurement form',state(d)),q(SB.No),click(d.cancelBtn))); print(temp())
  print('### group edit cancel->Yes'); n=len(ERRORS)
  def f(d):
    typ(el(d,'geometry.height'),'5'); q(SB.Yes); click(d.cancelBtn); wait(ms=200); print('group open after Yes',d.isVisible()); 
    if d.isVisible(): d.reject()
  opened(comm,{'type':['sample'],'_ids':[S,S]},f,1200); print('ERR',ERRORS[n:],temp())
  print('### timer after Save&Next')
  def f(d): typ(el(d,'name'),'aa'); print('before',d.checkThreadTimer.isActive()); click(d.saveNextBtn); wait(ms=200); print('after',d.checkThreadTimer.isActive()); q(SB.No); click(d.cancelBtn)
  opened(comm,{'type':['sample'],'_projectID':P},f,1200)
  comm.configuration['GUI']['autosave']='No'
  opened(comm,{'id':S},lambda d:(typ(el(d,'.chemistry'),'n'),d.checkThreadTimer.timeout.emit(),click(d.cancelBtn),print('No: open',d.isVisible(),temp())))
  finish(comm,w)
if __name__=='__main__': main()
