from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B,C='This is an example task','This is another example task','Data files'
  print('### same file twice in one folder')
  f=DATA/br(C)[0][1]; shutil.copy(f/'simple.csv',f/'simple_copy.csv')
  auto(); header(w,'btnMore','Scan project'); wait(ms=1500); print(pp(order(w))); print(br('simple.csv'))
  scenario(w,comm,'simple.csv onto A','simple.csv',A,'on'); print(br('simple.csv'))
  scenario(w,comm,'reorder folder C',C,A,'above'); print(br('simple.csv'))
  print('### empty area drop: file to project root')
  t=tree(w); 
  drag(w,'story.odt','Sensor','above'); print(pp(order(w)),br('story.odt'),check())
  print('### markdown/link item with common path into folder')
  scenario(w,comm,'Example_SOP.md onto A','Example_SOP.md',A,'on'); print(br('Example_SOP.md'))
  finish(comm,w)
if __name__=='__main__': main()
