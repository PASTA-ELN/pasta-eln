from tlib import *
def main():
  comm,w,pid,t=go()
  print(names(t)); shot(w,'table_1')
  # checkbox indicator click
  def box(n,mod=Qt.NoModifier):
    i=cell(t,n,0); r=t.table.visualRect(i); o=QStyleOptionViewItem(); t.table.initViewItemOption(o); o.rect=r; o.features|=QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
    p=t.table.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator,o,t.table).center()
    QTest.mouseClick(t.table.viewport(),Qt.LeftButton,mod,p); wait(ms=150); print('box',n,p,'checked',checked(t),'selected',selrows(t),t.selectedDocumentIds()!=[])
  box('alpha'); box('charlie'); box('charlie'); box('bravo',Qt.ControlModifier); box('bravo',Qt.ControlModifier)
  select(t,'alpha'); print('sel alpha',checked(t),selrows(t))
  box('charlie'); shot(w,'table_box')
  select(t,'alpha','delta'); print('alpha,delta',checked(t),selrows(t))
  sortBy(t,'name'); print('sort name',names(t),checked(t),selrows(t))
  sortBy(t,'name'); print('sort name',names(t),checked(t),selrows(t))
  sortBy(t,'chemistry'); print('sort chem',[(n,cell(t,n,3).data()) for n in names(t)],checked(t),selrows(t)); shot(w,'table_sorted')
  menu(t.actionMenu,'Toggle selection'); print('toggle',checked(t),selrows(t))
  menu(t.actionMenu,'Toggle selection'); print('toggle',checked(t),selrows(t))
  finish(comm,w)
if __name__=='__main__': main()
