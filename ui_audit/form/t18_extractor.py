from lib import *
def main():
  comm,w=start(); t=auto()
  comm.configuration['projectGroups'][comm.projectGroup]['addOns']['extractors']={'csv':{'measurement/csv/linesAndDots':'Lines and dots','measurement/csv/lines':'Only lines'}}
  for text in ('Save image','Only lines'):
    a=rec(M); n=len(ERRORS); f0=set(DATA.rglob('*'))
    def f(d):
      typ(el(d,'name'),'typed but unsaved.csv'); got=[]
      def pop():
        m=app.activePopupWidget(); got.append([x.text() for x in m.actions()]); [x.trigger() for x in m.actions() if x.text()==text]; m.close()
      QTimer.singleShot(200,pop); d.imageL.parentWidget().customContextMenuRequested.emit(QPoint(20,20)); wait(ms=6000)
      print('###',text,got,'name field now',el(d,'name').text(),'type',d.doc.get('type')); click(d.cancelBtn)
    opened(comm,{'id':M},f,8000); wait(ms=500); print(diff(a,rec(M)),[p.name for p in set(DATA.rglob('*'))-f0],ERRORS[n:])
  finish(comm,w)
if __name__=='__main__': main()
