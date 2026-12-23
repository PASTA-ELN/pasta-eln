from tlib import *
import pandas as pd
def main():
  comm,w,pid,t=go()
  print('nocol project visible',t.subTypeCombo.isVisible())
  sortBy(t,'name',2); print(names(t))
  out=TMP/'a'; FILES.append((str(out),'')); menu(t.moreMenu,'Export list as CSV'); print('csv',pd.read_csv(str(out)+'.csv',dtype=str).values.tolist())
  def F(i,col,txt,inv=False):
    f=t.filterRows[i]; f.column.setCurrentText(col); f.text.clear(); QTest.keyClicks(f.text,txt)
    if f.invert.isChecked()!=inv: click(f.invert)
    settle(); return names(t)
  menu(t.viewMenu,'Add filter'); f=t.filterRows[0]
  cols=[f.column.itemText(i) for i in range(f.column.count())]; print('cols',cols)
  for c,x in (('name','AL'),('tags','-'),('chemistry','20'),('comment','c_b'),('chemistry','>=30'),('chemistry','< 30'),('chemistry','> 9'),('chemistry','<=9'),('comment','a.'),('comment','(')): print(c,x,F(0,c,x),'inv',F(0,c,x,True))
  F(0,'comment','c_'); menu(t.viewMenu,'Add filter'); print('2nd cols',t.filterRows[1].column.count(),names(t)); print('two',F(1,'chemistry','>= 10'))
  menu(t.viewMenu,'Add filter'); print('three',F(2,'name','delta',True)); shot(w,'table_filters')
  FILES.append((str(out)+'2.csv','')); menu(t.moreMenu,'Export list as CSV'); print('csv filtered',pd.read_csv(str(out)+'2.csv',dtype=str).name.tolist(),'shown',names(t))
  FILES.append(('','')); menu(t.moreMenu,'Export list as CSV')
  click(t.filterRows[1].removeButton); settle(); print('middle removed',names(t),len(t.filterRows))
  F(0,'name','zzz'); print('empty',names(t)); 
  menu(t.viewMenu,'Add filter'); print('filter added while empty: columns',[t.filterRows[-1].column.itemText(i) for i in range(t.filterRows[-1].column.count())])
  while t.filterRows: click(t.filterRows[0].removeButton); wait(ms=100)
  settle(); print('all removed',names(t),t.filterW.isVisible())
  # filter survives tab switch
  menu(t.viewMenu,'Add filter'); F(0,'name','bravo'); tab(w,'device'); t=tab(w,'sample'); print('back',names(t),t.filterRows[0].text.text())
  tg=tab(w,'_tags_'); print('tags',names(tg)); menu(tg.viewMenu,'Add filter'); print([tg.filterRows[0].column.itemText(i) for i in range(tg.filterRows[0].column.count())])
  for c,x in (('tag','TODO'),('name','sample'),('type','x1'),('location','Pasta')):
    tg.filterRows[0].column.setCurrentText(c); tg.filterRows[0].text.setText(x); settle(); print(c,x,names(tg))
  # filter on empty table
  shot(w,'table_tags')
  finish(comm,w)
if __name__=='__main__': main()
