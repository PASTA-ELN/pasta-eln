from lib import *
def start2(sql=(), gui=True):
  """start, but modify the database (test data another part of Pasta could have written) before the app opens it"""
  comm,w=start(False); close_app(comm)
  con=sqlite3.connect(DATA/'pastaELN.db')
  for s,a in sql: con.execute(s,a)
  con.commit(); con.close()
  return open_app(gui)
def prop(i,k,v,u=''): return ('INSERT INTO properties VALUES (?,?,?,?)',(i,k,v,u))
