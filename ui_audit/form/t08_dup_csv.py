from lib import *
def main():
  comm,w=start(); t=auto(); a=rec(M); n=db('SELECT count(*) FROM main')
  def f(d): more(d,'Duplicate item'); wait(ms=600); typ(el(d,'name'),'copy of csv'); el(d,'comment').selectAll(); QTest.keyClicks(el(d,'comment'),'copy comment'); save(d)
  opened(comm,{'id':M},f,1500); wait(ms=500); print('count',n,db('SELECT count(*) FROM main')); print('ORIGINAL',diff(a,rec(M)))
  finish(comm,w)
if __name__=='__main__': main()
