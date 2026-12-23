from prep import *
def main():
  comm,w=start(); t=auto()
  print('### md content edit, trailing newline, then scan'); W=nid('procedure.md'); p=DATA/'PastasExampleProject/procedure.md'; h0=p.read_bytes(); a=rec(W)
  opened(comm,{'id':W},lambda d:(typ(el(d,'name'),'procedure.md'),QTest.keyClick(el(d,'content'),Qt.Key_End,Qt.ControlModifier),QTest.keyClicks(el(d,'content'),'ADDED'),save(d))); wait(ms=300)
  print('file',p.read_bytes()[-30:],h0[-30:]); print({k:v for k,v in diff(a,rec(W)).items() if k!='main.content'}, db('SELECT length(content) FROM main WHERE id=?',(W,)))
  import hashlib; print('dataHash in db',a['main.dataHash'],rec(W)['main.dataHash'],'len',len(a['main.dataHash']))
  from pasta_eln.backend_worker.worker import Task
  n=db('SELECT count(*) FROM main'); comm.uiRequestTask.emit(Task.SCAN,{'docID':P,'folderID':P}); wait(ms=9000); print('count',n,db('SELECT count(*) FROM main')); print({k:v for k,v in diff(a,rec(W)).items()})
  print('### worklog content edit'); L=nid('worklog.log'); a=rec(L); opened(comm,{'id':L},lambda d:(print(len(el(d,'content').toPlainText()),len((DATA/'PastasExampleProject/worklog.log').read_text())),save(d)),1200); wait(ms=300); print(diff(a,rec(L)))
  print('### project of a new item inside a project keeps', ); 
  finish(comm,w)
if __name__=='__main__': main()
