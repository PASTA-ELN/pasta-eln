from pcommon import *
def remove(w,name):
  click(tree(w).viewport(),tree(w).visualRect(find(w,name)).topLeft()+QPoint(60,12)); settle(); wait(ms=300)
  menu(w.body.detailsW.actionsMenu,'Remove'); settle(); wait(ms=500); reopen(w,comm_)
def main():
  global comm_
  comm,w=start(); comm_=comm; w.resize(1600,3000); settle(); watch(comm)
  A='This is an example task'
  for n in ('First','new item'): save_as(n); context(w,A,'Add child folder'); wait(ms=500); reopen(w,comm)
  p=br('new item')[0][1]; (DATA/p/'precious.txt').write_text('precious'); autoT.timeout.connect(_acc); autoT.start(100)
  reported(lambda: context(w,A,'Scan folder')); print(br('First')[0][:2],[x[:2] for x in br('new item')])
  remove(w,'First'); print('after removing First',br('First') if db("SELECT 1 FROM main WHERE name='First'") else 'gone',[x[:2] for x in br('new item')])
  autoT.stop(); autoT.timeout.disconnect(_acc); auto()
  cancel_form(); context(w,A,'Add child folder'); wait(ms=500); print('after Add child folder > Cancel',db("SELECT id,child,path FROM branches JOIN main USING(id) WHERE name='new item'"),check()); reopen(w,comm); print(names(w)[:5])
  print([str(x.relative_to(DATA)) for x in (DATA/br(A)[0][1]).rglob('*')])
  finish(comm,w)
def _acc():
  d=QApplication.activeModalWidget()
  if d is None or getattr(d,'_seen',0): return
  if isinstance(d,QMessageBox):
    d._seen=1; print('  MSG',d.text(),[b.text() for b in d.buttons()]); next(b for b in d.buttons() if 'emove' in b.text() or b.text()in('&Yes','OK')).click()
  elif isinstance(d,MessageDialog): d._seen=1; d.accept()
if __name__=='__main__': main()
