from cfg import *
def main():
  comm,w=start(); hits=0; N=6
  for i in range(N):
    e=TMP/f'empty{i}'; e.mkdir(); before=len(msgs()); btnA=QMessageBox.No if i%2 else QMessageBox.Yes
    n=len(ERRORS)
    def h(d,t):
      FILES.append(str(e)); click(t.row1Button); answer(btnA); click(btn(t,'Save'))
    openConf(w,h,'Project group'); wait(ms=1500); 
    m=msgs()[before:]; hits+=bool(m); print(i, btnA.name, 'prompt:', m, 'files', [x.name for x in e.iterdir()], 'docTypes', sqlite3.connect(e/'pastaELN.db').execute('select count(*) from docTypes').fetchall(), newErr(n))
    wait(ms=14000-1500) if not m and False else None
  print('spurious upgrade prompts', hits,'of',N); finish(comm,w)
if __name__=='__main__': main()
