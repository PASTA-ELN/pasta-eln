from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  print('### add items')
  context(w,A,None); 
  for sub,nm in (('Samples','S1'),('Devices','D1'),('Workflows','W1'),('Measurements','M1')):
    save_as(nm); context(w,A,'Add item',sub); wait(ms=700); print(sub,LAST2 if sub=='Samples' else '',db('SELECT type FROM main WHERE name=?',(nm,)),br(nm), nm in names(w))
  print('all submenu',LAST2)
  n=len(db('SELECT * FROM main')); cancel_form(); context(w,A,'Add item','Samples'); print('cancel adds nothing',n==len(db('SELECT * FROM main')))
  reopen(w,comm); print(names(w)[:7],check())
  print('### compact/full item view'); 
  for k in range(2): context(w,A,'Compact/Full item view'); print(db('SELECT gui FROM main WHERE name=?',(A,)),[m['gui'] for d,nn,m,i in items(w) if nn==A])
  context(w,'simple.png','Compact/Full item view'); print('two-location item',[m['gui'] for d,nn,m,i in items(w) if nn=='simple.png']); 
  shot(w,'project_compact')
  comm,w=restart(comm,w); w.resize(1600,3000); settle(); watch(comm); print('restart',[m['gui'] for d,nn,m,i in items(w) if nn=='simple.png'],check())
  print('### scan folder: only that folder')
  (DATA/br(A)[0][1]/'inA.txt').write_text('aaa'); (DATA/br(C)[0][1]/'inC.txt').write_text('ccc'); (DATA/br(A)[0][1]/'diskdir'/'deep').mkdir(parents=True); (DATA/br(A)[0][1]/'diskdir'/'deep'/'x.txt').write_text('x')
  reported(lambda: context(w,A,'Scan folder')); print(br('inA.txt'),br('inC.txt'),br('x.txt')); print(pp(order(w)[:9]))
  print('### scan project'); os.remove(DATA/br('simple.csv')[0][1])
  reported(lambda: header(w,'btnMore','Scan project')); print(br('inC.txt'),'deleted file gone',br('simple.csv'),check())
  finish(comm,w)
if __name__=='__main__': main()
