from lib import *
def main():
  comm,w=start(); t=auto()
  opened(comm,{'type':['x0']},lambda d:(typ(el(d,'name'),'Second'),save(d))); wait(ms=300)
  def ch(d): more(d,'Show advanced'); c=d.projectComboBox; c.setCurrentIndex(c.findText('Second')); save(d)
  from pasta_eln.backend_worker.worker import Task
  comm.uiRequestTask.emit(Task.HIDE_SHOW,{'docID':S}); wait(ms=300); a=rec(S)
  opened(comm,{'id':S},ch); wait(ms=300); print('hidden sample moved',a['branch0'],rec(S)['branch0'])
  F=nid('Data files'); a=rec(F); n=len(ERRORS); opened(comm,{'id':F},ch); wait(ms=600); print('folder',diff(a,rec(F)),ERRORS[n:])
  for i,p in db("SELECT id,path FROM branches WHERE path!='*'"): 
    if not (DATA/p).exists(): print('  path in DB missing on disk:',db('SELECT name FROM main WHERE id=?',(i,)),p)
  print('on disk',sorted(p.name for p in (DATA/'Second').iterdir()),sorted(p.name for p in (DATA/'PastasExampleProject').iterdir())); print('csv',rec(M)['branch0'])
  a=rec(F); n=len(ERRORS); opened(comm,{'id':F},lambda d:(typ(el(d,'name'),'Data files 2'),save(d))); wait(ms=500); print('edit afterwards',diff(a,rec(F)),ERRORS[n:])
  finish(comm,w)
if __name__=='__main__': main()
