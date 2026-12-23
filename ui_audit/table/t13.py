from tlib import *
def main():
  comm,w,pid,t=go(False,'measurement')
  c=lambda: [[t.table.model().index(r,i).data() for i in range(t.table.model().columnCount())] for r in range(t.table.model().rowCount())]
  H=[t.table.model().headerData(i,Qt.Horizontal) for i in range(t.table.model().columnCount())]; print(H,c())
  menu(t.viewMenu,'Add filter'); f=t.filterRows[0]
  for col in H[1:]:
    f.column.setCurrentText(col)
    val=next((x[H.index(col)] for x in c() if x[H.index(col)]!='-'),'-'); f.text.setText(val); settle(); print('filter',col,repr(val),names(t)); f.text.clear(); settle()
  click(f.removeButton); settle()
  sortBy(t,'name',1); print(names(t)); 
  sha=lambda: db("SELECT name,type,image,extractorHash,(SELECT group_concat(key||value) FROM properties p WHERE p.id=main.id) FROM main WHERE type LIKE 'measurement%'")
  import sqlite3
  con=sqlite3.connect(str(DATA/'pastaELN.db')); con.execute("UPDATE main SET image='old'"); con.commit(); con.close()
  select(t,'simple.csv'); msg('rerun'); menu(t.actionMenu,'Rerun'); settle(); wait(ms=4000); print([(n,ty,i[:12]) for n,ty,i,_,_ in sha()],names(t))
  # delete a measurement: on-disk result, two branches
  files=lambda: sorted(str(p.relative_to(DATA)) for p in DATA.rglob('*') if 'simple' in p.name)
  print(files()); select(t,'simple.png'); answer(); menu(t.actionMenu,'Remove selected'); settle(); print(files(),names(t),db("SELECT count(*) FROM branches WHERE id NOT IN (SELECT id FROM main)"))
  u=tab(w,'-'); print(names(u)); select(u,'story.odt'); menu(u.actionMenu,'Hide/show'); settle(); print(db("SELECT name,show FROM main JOIN branches USING(id) WHERE type LIKE '-%'")); sortBy(u,'name',2); select(u,'example.tif'); msg('rerun u'); menu(u.actionMenu,'Rerun'); settle(); wait(ms=3000); print(names(u),db("SELECT name,type FROM main WHERE type LIKE '-%' OR name='example.tif'"))
  finish(comm,w)
if __name__=='__main__': main()
