from tlib import *
def main():
  comm,w,pid,t=go()
  A=lambda: sorted(n for n,in db("SELECT name FROM main WHERE type LIKE 'sample%'"))
  # cancel
  select(t,'alpha'); answer(QMessageBox.StandardButton.No); menu(t.actionMenu,'Remove selected'); settle(); print('cancel',A())
  # sort then click a different row, then delete
  select(t,'alpha','delta'); sortBy(t,'name'); print(names(t),'checked',checked(t),'highlight',selrows(t)); shot(t,'table_sort_highlight')
  select(t,'bravo'); print('after plain click on bravo: checked',checked(t),'highlight',selrows(t)); shot(t,'table_sort_highlight2')
  answer(); menu(t.actionMenu,'Remove selected'); settle(); print('after delete',A())
  addSamples(comm,pid,[('k1','1'),('k2','2'),('k3','3')]); t.refresh(); settle()
  # toggle: highlight
  select(t,'k1'); menu(t.actionMenu,'Toggle selection'); print('toggle checked',checked(t),'hl',selrows(t))
  select(t,'k2'); print('click k2: checked',checked(t),'hl',selrows(t))
  finish(comm,w)
if __name__=='__main__': main()
