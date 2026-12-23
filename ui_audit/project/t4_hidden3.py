from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B,S='This is an example task','This is another example task','This is an example subtask'
  print('### child moved out of a hidden folder'); 
  scenario(w,comm,'B onto A (visible)',B,A,'on'); hide(w,A); print('A hidden: ',br(A),br(B),br(S)[0][:3])
  scenario(w,comm,'B out of hidden A, above Data files',B,'Data files','above'); print(br(B),br(S)[0][:3])
  header(w,'btnVisibility','Hide hidden items'); print('B and its children visible?',pp(order(w)))
  header(w,'btnVisibility','Show hidden items')
  print('### reorder while hidden items are not shown')
  finish(comm,w)
if __name__=='__main__': main()
