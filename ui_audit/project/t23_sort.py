from pcommon import *
def main():
  comm,w=start(); close_app(comm,w)
  from pasta_eln.addons import updateAddOnList
  from pasta_eln.backend_worker.worker import Task
  updateAddOnList('research'); comm,w=open_app(); w.resize(1600,3000); settle()
  T=[]; comm.uiRequestTask.connect(lambda t,d: T.append((t.name,d['childOld'],d['childNew'])) if t is Task.MOVE_LEAVES else None)
  B='This is another example task'
  answer(QMessageBox.StandardButton.No); context(w,B,'Project add-ons','Sort child items'); wait(ms=2000)
  print('descending:',[n for d,n in order(w) if d==1][:3],'expected simple.png?/another/an ; moves requested',len(T),T[:4])
  finish(comm,w)
if __name__=='__main__': main()
