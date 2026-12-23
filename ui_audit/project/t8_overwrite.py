from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  a,c=DATA/br(A)[0][1],DATA/br(C)[0][1]
  (a/'data.csv').write_text('a,b\n1,1\n2,2\n3,3\n'); (c/'data.csv').write_text('a,b\n1,7\n2,8\n3,9\n')
  reported(lambda: header(w,'btnMore','Scan project')); print(pp(order(w)))
  for r in db("SELECT id,name,path FROM branches JOIN main USING(id) WHERE path LIKE '%data.csv'"): print(r)
  scenario(w,comm,'A/data.csv onto C','data.csv',C,'on'); 
  for r in db("SELECT id,name,path FROM branches JOIN main USING(id) WHERE path LIKE '%data.csv'"): print(r)
  for f in DATA.rglob('*data.csv'): print(f.relative_to(DATA), repr(f.read_text()))
  finish(comm,w)
if __name__=='__main__': main()
