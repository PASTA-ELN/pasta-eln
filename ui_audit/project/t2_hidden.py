from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B,C='This is an example task','This is another example task','Data files'
  S='This is an example subtask'
  print('### 1 hide child, move its parent folder, unhide child')
  hide(w,S); print(br(S)); scenario(w,comm,'A below: move B above A',B,A,'above'); print('after move',br(S))
  hide(w,S); print('after unhide', br(S)); header(w,'btnVisibility','Hide hidden items'); print('visible after unhide?', S in names(w))
  header(w,'btnVisibility','Show hidden items')
  print('### 2 hide A, nest B in A')
  hide(w,A); print(br(A)); scenario(w,comm,'B onto hidden A',B,A,'on'); print(br(B),br(S),br('This is another example subtask'))
  on_modal(lambda d:(print('DIALOG',d.windowTitle(),d.text()),d.close()),QMessageBox,8)
  header(w,'btnVisibility','Hide hidden items'); wait(ms=500)
  print('tree now', pp(order(w)) if tree(w) else None); shot(w,'project_2')
  finish(comm,w)
if __name__=='__main__': main()
