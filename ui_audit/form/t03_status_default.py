from prep import *
def main():
  comm,w=start2([("DELETE FROM properties WHERE key='.status'",())]); t=auto()
  a=rec(P); opened(comm,{'id':P},lambda d:(print('shown',el(d,'.status').currentText()),save(d))); wait(ms=300); print('no status stored, only opened+saved:',diff(a,rec(P)))
  close_app(comm,w)
  con=sqlite3.connect(DATA/'pastaELN.db'); con.execute("UPDATE properties SET value='on hold' WHERE key='.status'"); con.commit(); con.close()
  comm,w=open_app(); a=rec(P); opened(comm,{'id':P},lambda d:save(d)); wait(ms=300); print('value not in list, only opened+saved:',diff(a,rec(P)))
  finish(comm,w)
if __name__=='__main__': main()
