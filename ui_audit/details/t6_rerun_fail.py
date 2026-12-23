from common import *
def dump(ids=None):
  for r in db("select b.id,b.stack,b.path,m.name,m.type,substr(m.comment,1,30) from branches b join main m on b.id=m.id where b.path like '%simple%'"): print('  ',r[0][:6],'/'.join(x[:6] for x in r[1].split('/')),r[2:])
  print('   props',[ (a[:6],b,c[:20]) for a,b,c in db("select id,key,value from properties where id like 'm-%' or id like '--%'") if 'orkflow' in b or 'ample' in b][:9])
def main():
  comm,w,D=setupX() if os.environ.get('X') else setup(); auto()
  mode=os.environ.get('M','corrupt')
  f=DATA/'PastasExampleProject/002_DataFiles/simple.csv'
  if mode=='corrupt': f.write_bytes(b'garbage\x00'); name='simple.csv'
  if mode=='badpng': (DATA/'PastasExampleProject/002_DataFiles/simple.png').write_bytes(b'not a png'); name='simple.png'
  if mode=='missing': f.unlink(); name='simple.csv'
  if mode=='ok': name='simple.png'
  if mode=='unident':
    import sqlite3; c=sqlite3.connect(DATA/'pastaELN.db',timeout=5); c.execute("update main set type='-' where name='simple.png'"); c.commit(); c.close(); name='simple.png'
  dump(); i=nid(name)
  table(w,'measurement' if mode!='unident' else '-',comm,name); a=entries(D.actionsMenu); print(a)
  lab=a[0].split('>')[1]
  pick(D.actionsMenu,os.environ.get('L',lab)); print(dlg(3000)); dump(); print('details still',D.docID[:6],D.isVisible(),'in db',db('select count(*) from main where id=?',(D.docID,)))
  finish(comm,w)
if __name__=='__main__': main()
