from lib import *
def main():
  comm,w=start(); t=auto()
  for i,n in db('SELECT id,name FROM main'):
    a=rec(i); files={p:p.read_bytes() for p in DATA.rglob('*') if p.is_file() and p.suffix!='.db' and '.id_' not in p.name}
    k=opened(comm,{'id':i},lambda d:(keys(d),save(d))[0])
    wait(ms=300); b=rec(i)
    f2={p:p.read_bytes() for p in DATA.rglob('*') if p.is_file() and p.suffix!='.db' and '.id_' not in p.name}
    print(n,a['main.type'],'DIFF',diff(a,b),'FILES',[str(p.name) for p in files.keys()|f2.keys() if files.get(p)!=f2.get(p)])
  finish(comm,w)
if __name__=='__main__': main()
