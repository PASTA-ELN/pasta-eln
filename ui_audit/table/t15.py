from tlib import *
from PySide6.QtWidgets import QMenu
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go()
  sortBy(t,'name',1)
  # user flow: list is sorted; go Home, click the item in the tree, Details > View > View in list
  from PySide6.QtWidgets import QTreeView
  body=__import__('pasta_eln.ui.body.body',fromlist=['Body']).Body; tb=w.findChildren(body)[0].tabWidget; click(tb.tabBar(),tb.tabBar().tabRect(0).center()); settle()
  tv=next(x for x in w.findChildren(QTreeView) if x.isVisible()); tv.expandAll(); settle()
  bid=db("SELECT id FROM main WHERE name='delta'")[0][0]
  def find(p):
    for r in range(tv.model().rowCount(p)):
      i=tv.model().index(r,0,p)
      if bid in str(tv.model().itemFromIndex(i).data()): return i
      if (j:=find(i)): return j
  i=find(tv.rootIndex()); tv.scrollTo(i); wait(ms=100); click(tv.viewport(),tv.visualRect(i).center()); settle()
  from pasta_eln.ui.details.details import Details,Command
  d=w.findChildren(Details)[0]; print('details id ok',d.docID==bid); click; print('details',[ (type(b).__name__,b.text()) for b in d.findChildren(QPushButton) if b.isVisible()],[a.text() for m in d.findChildren(QMenu) for a in m.actions()])
  d.openMenu.aboutToShow.emit(); a=[a for a in d.openMenu.actions() if 'list' in a.text().lower()]
  if a:
    a[0].trigger(); settle(); print('triggered',a[0].text(),'on delta: list',names(t),'highlight',selrows(t),'checked',checked(t)); shot(w,'table_openlist')
    answer(); menu(t.actionMenu,'Remove selected'); settle(); print('removed; left',names(t))
  finish(comm,w)
if __name__=='__main__': main()
