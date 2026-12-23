from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B,C='This is an example task','This is another example task','Data files'
  hide(w,A); header(w,'btnVisibility','Hide hidden items'); print(pp(order(w)))
  scenario(w,comm,'hidden A not shown; C above B',C,B,'above'); 
  for n in (A,B,C): print(n,br(n)[0][:3])
  scenario(w,comm,'sample above C','Example sample',C,'above')
  scenario(w,comm,'Sensor above B','Sensor',B,'above')
  header(w,'btnVisibility','Show hidden items'); print(pp(order(w))); show(w); dbtree()
  finish(comm,w)
if __name__=='__main__': main()
