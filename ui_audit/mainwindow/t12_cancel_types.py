from common import *
def main():
  comm,w=start(); store=[]; msg(store)
  f=TMP/'p.eln'; FILES.append((str(f),'')); trig(w,'Export project as ELN'); wait(lambda: store); settle()
  from pasta_eln.ui.data_hierarchy.doc_types_eln import DocTypeImportDialog
  comm.uiSendSQL.emit([{'type':'one','cmd':"DELETE FROM docTypeSchema WHERE docType='sample' AND name='chemistry'"}]); settle()
  sc=lambda: db("select name from docTypeSchema where docType='sample'")
  n=db('select count(*) from main'); s0=sc(); seen=[]
  on_modal(lambda d:(seen.append(d.windowTitle()), d.reject()), DocTypeImportDialog)
  store.clear(); FILES.append((str(f),'')); trig(w,'Import ELN into project'); wait(lambda: store,25); settle(); wait(ms=500)
  print('dialog', seen, 'cancelled; items before/after', n, db('select count(*) from main'), 'schema same', s0==sc(), store[0][1][:60])
  on_modal(lambda d:(seen.append(d.windowTitle()), next(b for b in d.findChildren(QWidget) if hasattr(b,'text') and callable(b.text) and b.text()=='Import').click()), DocTypeImportDialog)
  store.clear(); FILES.append((str(f),'')); trig(w,'Import ELN into project'); wait(lambda: len(store)>1,25); wait(ms=500); print([x[0] for x in store], len(sc()), len(s0), db('select count(*) from main'))
  # hidden item visibility of project change & redraw
  finish(comm,w)
if __name__=='__main__': main()
