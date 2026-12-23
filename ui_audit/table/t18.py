from tlib import *
from pasta_eln.ui.form.form import Form
def main():
  # leftovers: hide twice in tags view via two-branch item is t10; here: rerun with sort+filter on several, CSV of gallery, sort toggles persist after refresh, sort on tags/x0, sidebar after x0 delete
  comm,w,pid,t=go()
  sortBy(t,'name',2); t.refresh(); settle(); print('sort kept',names(t))
  sortBy(t,'chemistry',1); print('numeric sort asc',[cell(t,n,3).data() for n in names(t)])
  select(t,'bravo'); 
  g=tab(w,'_tags_'); sortBy(g,'tag',2); print('tags sorted',names(g)); 
  got=[]
  def ed(d): got.append(d.doc.get('name')); btn(d,'Cancel').click()
  p=g.table.visualRect(g.table.model().index(0,1)).center(); real=g.table.model().index(0,2).data(); on_modal(ed,Form,6); QTest.mouseClick(g.table.viewport(),Qt.LeftButton,Qt.NoModifier,p); QTest.mouseDClick(g.table.viewport(),Qt.LeftButton,Qt.NoModifier,p); settle(); print('tags dbl',real,got)
  # hidden toggle writes config only; other tabs in the same session
  t=tab(w,'sample'); menu(t.viewMenu,'hidden items'); settle(); d=tab(w,'device'); print('devices label',d.showHiddenAction.text(),'after hiding in Samples')
  finish(comm,w)
if __name__=='__main__': main()
