from prep import *
def main():
  m=lambda dt,n:("UPDATE docTypeSchema SET mandatory='T' WHERE docType=? AND name=?",(dt,n))
  comm,w=start2([m('measurement','sample'),m('device','comment'),m('sample','tags'),m('sample','chemistry'),("UPDATE docTypeSchema SET list='x0' WHERE docType='device' AND name='vendor'",()),("UPDATE properties SET value=? WHERE key='.vendor'",(P,))]); t=auto()
  def go(title,doc,fn):
    n=len(ERRORS); print('###',title); opened(comm,doc,fn,1300); wait(ms=200); print('  ERR',[e.strip().splitlines()[-1] for e in ERRORS[n:]]); print('  msgs',[c for c in CALLS if 'AUTO' in c[0]]); CALLS.clear()
  def done(d): save(d); wait(ms=500); print('  open after save',d.isVisible()); d.isVisible() and click(d.cancelBtn)
  go('mandatory combo',{'id':M},lambda d:(el(d,'.sample').setCurrentIndex(1),done(d)))
  go('mandatory comment',{'id':nid('Big instrument')},lambda d:(print('  vendor list (x0)',[el(d,'.vendor').itemText(i) for i in range(el(d,'.vendor').count())]),done(d)))
  go('mandatory tags',{'id':S},done)
  finish(comm,w)
if __name__=='__main__': main()
