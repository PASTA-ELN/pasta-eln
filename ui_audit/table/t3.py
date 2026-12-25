from tlib import *
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go()
  S=lambda: db("SELECT name,comment,(SELECT group_concat(tag) FROM tags WHERE tags.id=main.id),(SELECT group_concat(value) FROM properties p WHERE p.id=main.id AND key='.chemistry'),type FROM main WHERE type LIKE 'sample%' ORDER BY name")
  # sort + filter active, then group edit
  sortBy(t,'name',2); menu(t.viewMenu,'Add filter'); f=t.filterRows[0]; f.column.setCurrentText('comment'); QTest.keyClicks(f.text,'c_'); settle(); print(names(t))
  select(t,'charlie','alpha'); print(checked(t),selrows(t))
  def cancel(d):
    d.textEdit_comment.setPlainText('XX'); btn(d,'Cancel').click()
  on_modal(cancel,Form); b=S(); menu(t.actionMenu,'Edit group'); settle(); print('cancel unchanged',b==S(), 'checked after',checked(t))
  select(t,'charlie','alpha')
  def ge(d):
    print('fields',d.allUserElements); d.textEdit_comment.setPlainText('GROUP'); shot(d,'table_group'); btn(d,'Save').click()
  on_modal(ge,Form); menu(t.actionMenu,'Edit group'); settle(); print(*S(),sep='\n'); print('names',names(t))
  t.removeFilter if 0 else click(f.removeButton); settle(); print('removed',names(t),t.filterW.isVisible())
  # sequential edit in displayed order; second cancelled
  select(t,'delta','alpha','bravo'); print('sel',checked(t)); seen=[]
  def se(d):
    n=d.doc.get('name') or d.key_0.text(); seen.append((n,d.windowTitle())); d.textEdit_comment.setPlainText('SEQ')
    if len(seen)==2: btn(d,'Cancel').click()
    else:
      on_modal(se,Form); btn(d,'Save').click()
  on_modal(se,Form); menu(t.actionMenu,'Edit sequentially'); settle(); print(seen); print(*S(),sep='\n')
  # nothing selected
  t.refresh(); settle(); print('none',any(t.model.checkedRows))
  for a in ('Edit group','Edit sequentially','Hide/show','Rerun','Export selected','Remove selected'): menu(t.actionMenu,a); settle(); print(a,'enabled w/o selection; modal',QApplication.activeModalWidget())
  finish(comm,w)
if __name__=='__main__': main()
