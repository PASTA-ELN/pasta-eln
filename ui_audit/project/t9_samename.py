from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A='This is an example task'
  for i in range(2):
    save_as('Data'); context(w,A,'Add child folder'); wait(ms=500)
  p=DATA/br(A)[0][1]; print(pp(order(w)[:4]),[x[:2] for x in br('Data')])
  for k,(c,q,*_) in enumerate(br('Data')): (DATA/q/f'file{k}.txt').write_text(f'content {k}')
  reported(lambda: context(w,A,'Scan folder'))
  print(sorted(str(x.relative_to(p)) for x in p.rglob('*'))); print(pp(order(w)[:6]))
  scenario(w,comm,'second Data above first Data','Data','Data','above',nth=1,dnth=0)
  dbtree(); print(sorted(str(x.relative_to(p)) for x in p.rglob('*')))
  finish(comm,w)
if __name__=='__main__': main()
