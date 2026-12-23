from lib import *
def allids(): return {r[0] for r in db('SELECT id FROM main')}
def show(b):
  for i in allids()-b: print('  NEW',{k:str(v)[:120] for k,v in rec(i).items() if v not in('',[])})
def main():
  comm,w=start(); t=auto()
  print('### save & next twice'); b=allids()
  def f(d):
    typ(el(d,'name'),'one'); more(d,'Add key-value'); typ(d.keyLabels[0],'color'); typ(d.values[0],'red'); typ(el(d,'.chemistry'),'A'); typ(el(d,'geometry.width'),'1')
    d.gradeChoices.setCurrentIndex(2); QTest.keyClicks(el(d,'comment'),'c1'); click(d.saveNextBtn); wait(ms=500); print('open',d.isVisible(),'timer',d.checkThreadTimer.isActive())
    typ(el(d,'name'),'two'); typ(d.values[0],'blue'); typ(el(d,'.chemistry'),'B'); typ(el(d,'geometry.width'),''); d.gradeChoices.setCurrentIndex(0); click(d.saveNextBtn); wait(ms=500); click(d.cancelBtn)
  opened(comm,{'type':['sample'],'_projectID':P},f,2500); show(b)
  for i in ('Example sample','procedure.md','simple.png','Data files'):
    print('### duplicate',i); X=nid(i); b=allids(); a=rec(X)
    con=sqlite3.connect(DATA/'pastaELN.db'); con.execute("UPDATE main SET externalId='77' WHERE id=?",(X,)); con.commit(); con.close(); a=rec(X)
    def f(d):
      more(d,'Duplicate item'); wait(ms=600); print('open',d.isVisible(),'title',d.windowTitle(),'new after click:',len(allids()-b),'orig',diff(a,rec(X)))
      typ(el(d,'name'),'copy of '+i); save(d)
    opened(comm,{'id':X},f,2200); wait(ms=500); show(b); print('  ORIGINAL',diff(a,rec(X)))
  print('### duplicate then cancel'); b=allids()
  opened(comm,{'id':S},lambda d:(more(d,'Duplicate item'),wait(ms=500),click(d.cancelBtn)),1500); print('new items',len(allids()-b))
  finish(comm,w)
if __name__=='__main__': main()
