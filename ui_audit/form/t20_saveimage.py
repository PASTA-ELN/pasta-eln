from lib import *
def main():
  comm,w=start(); t=auto()
  comm.configuration['projectGroups'][comm.projectGroup]['addOns']['extractors']={'csv':{'measurement/csv/linesAndDots':'Lines and dots'}}
  def f(d):
    typ(el(d,'name'),'typed but unsaved.csv')
    def pop(): m=app.activePopupWidget(); [x.trigger() for x in m.actions() if x.text()=='Save image']; m.close()
    QTimer.singleShot(200,pop); d.imageL.parentWidget().customContextMenuRequested.emit(QPoint(20,20)); t0=time.time()
    for _ in range(30):
      wait(ms=500)
      if 'type' in d.doc: break
    print('after s',round(time.time()-t0,1),'name',el(d,'name').text(),'doc keys',list(d.doc)[:5]); click(d.cancelBtn)
  opened(comm,{'id':M},f,17000)
  # save immediately after the menu action
  a=rec(M); n=len(ERRORS)
  def f(d):
    typ(el(d,'name'),'typed.csv')
    def pop(): m=app.activePopupWidget(); [x.trigger() for x in m.actions() if x.text()=='Save image']; m.close()
    QTimer.singleShot(200,pop); d.imageL.parentWidget().customContextMenuRequested.emit(QPoint(20,20)); wait(ms=300); save(d); wait(ms=300); print('open after Save',d.isVisible()); d.isVisible() and click(d.cancelBtn)
  opened(comm,{'id':M},f,9000); print(diff(a,rec(M)),[e[-200:] for e in ERRORS[n:]])
  finish(comm,w)
if __name__=='__main__': main()
