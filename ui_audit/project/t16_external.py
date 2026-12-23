from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  ext=TMP/'ext'; ext.mkdir(); 
  for n,t in (('one.txt','111'),('two.txt','222'),('data.csv','a,b\n1,2\n3,4\n5,6\n')): (ext/n).write_text(t)
  (ext/'mydir'/'inner').mkdir(parents=True); (ext/'mydir'/'inner'/'i.txt').write_text('iii')
  print('### two files + dir on folder A'); reported(lambda: drop(w,A,[ext/'one.txt',ext/'two.txt',ext/'mydir'])); print(pp(order(w)[:8]),check(),'originals kept',sorted(x.name for x in ext.iterdir()))
  print('### same file again'); reported(lambda: drop(w,A,[ext/'one.txt'])); print(br('one.txt'))
  print('### other content, same name'); (ext/'one.txt').write_text('new'); reported(lambda: drop(w,A,[ext/'one.txt'])); print(db("SELECT name,path FROM branches JOIN main USING(id) WHERE path LIKE '%one%'")); 
  print('### on item with file'); n=len(REPORTS); drop(w,'simple.csv',[ext/'two.txt']); wait(ms=600); print(len(REPORTS)==n)
  print('### on empty area below tree'); t=tree(w); w.resize(1600,3400); settle(); p=QPoint(400,t.viewport().height()-5); print('index valid',t.indexAt(p).isValid()); drop(w,None,[ext/'two.txt'],where=p); wait(ms=600)
  print('### two files on sample without file'); drop(w,'Example sample',[ext/'two.txt',ext/'one.txt']); wait(ms=600)
  print('### dir on sample'); drop(w,'Example sample',[ext/'mydir']); wait(ms=600)
  print('### one csv on sample'); b=db("SELECT * FROM main WHERE name='Example sample'"); pr=db("SELECT key,value FROM properties WHERE id=?",(did('Example sample'),))
  sid=did('Example sample'); reported(lambda: drop(w,'Example sample',[ext/'data.csv'])); 
  print('id same',db('SELECT id,type,name FROM main WHERE id=?',(sid,)),db("SELECT id,type,name,path FROM branches JOIN main USING(id) WHERE path LIKE '%data.csv'"), 'properties kept',set(pr)<=set(db("SELECT key,value FROM properties WHERE id=?",(sid,)))); print(pp(order(w)),check())
  finish(comm,w)
if __name__=='__main__': main()
