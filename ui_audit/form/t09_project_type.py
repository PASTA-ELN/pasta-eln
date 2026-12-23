from lib import *
def files(): return sorted(p.relative_to(DATA).as_posix() for p in DATA.rglob('*') if p.name in('procedure.md','simple.csv','simple.png') or p.is_dir())
def main():
  comm,w=start(); t=auto()
  opened(comm,{'type':['x0']},lambda d:(typ(el(d,'name'),'Second'),save(d))); wait(ms=300); Q=nid('Second')
  def change(i,name,ret=False,open_=None):
    a=rec(i); fl=files()
    def f(d):
      more(d,'Show advanced'); c=d.projectComboBox; print(' choices',[c.itemText(k) for k in range(c.count())],'current',c.currentText()); c.setFocus()
      k=c.findText(name); assert k>=0; QTest.keyClick(c,Qt.Key_Home); [QTest.keyClick(c,Qt.Key_Down) for _ in range(k)]; print(' now',c.currentText()); save(d)
    opened(comm,{'id':i},f,1200); wait(ms=500); print('  ',diff(a,rec(i))); f2=files(); print('   files -',set(fl)-set(f2),'+',set(f2)-set(fl)); 
  print('### sample -> Second'); change(S,'Second')
  print('### sample -> not assigned'); change(S,'- not assigned -')
  print('### unassigned -> Second'); change(S,'Second')
  print('### procedure.md -> Second'); change(nid('procedure.md'),'Second')
  print('### csv in folder -> Second'); change(M,'Second')
  print('### folder with subfolders -> Second'); k=nid('This is an example subtask'); k0=rec(k); change(nid('This is another example task'),'Second'); print('  child',diff(k0,rec(k)), rec(nid('simple.png'))['branch1'])
  from pasta_eln.backend_worker.worker import Task
  rep=[]; comm.backendThread.worker.beSendTaskReport.connect(lambda *x: rep.append(x)); comm.uiRequestTask.emit(Task.CHECK_DB,{'style':'text'}); wait(ms=2500); print([l for r in rep for l in str(r[1]).splitlines() if '**' in l])
  finish(comm,w)
if __name__=='__main__': main()
