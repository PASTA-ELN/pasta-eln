from common import *
from pasta_eln.ui.details.node_item import NodeItem
from pasta_eln.ui.details.details_hier_item import DetailsHierItem
from PySide6.QtWidgets import QGraphicsLineItem
def nodes(R): return sorted((i.toolTip(),round(i.pos().x()),round(i.pos().y())) for i in R.scene.items() if isinstance(i,NodeItem))
def names(R): return [n[0][:14] for n in nodes(R)]
def lines(R): return len([i for i in R.scene.items() if isinstance(i,QGraphicsLineItem)]), len([i for i in R.scene.items() if isinstance(i,QGraphicsLineItem) and i.pen().color().name()=='#4d8dcc'])
def sec(D,t): return next(s for s in [D.bodyL.itemAt(i).widget() for i in range(D.bodyL.count())] if s and s.toggle.text()==t)
def main():
  comm,w,D=setup(); auto(); R=D.relationshipView
  import sqlite3
  # link via Edit dialog data path: the measurement form saves a docID in .sample
  comm.uiRequestTask.emit(Task.EDIT_DOC,{'doc':{'id':nid('simple.csv'),'type':['measurement','csv','linesAndDots'],'name':'simple.csv','':{'sample':nid('Example sample'),'workflow/procedure':nid('procedure.md')}},'newProjID':[]}); wait(ms=900)
  print('props',db("select key,value from properties where id=?",(nid('simple.csv'),)), REP[-1:])
  table(w,'measurement',comm,'simple.csv'); 
  for s in ['Details','User Metadata','Vendor Metadata','ELN Details']:
    x=sec(D,s); v=x.contentWidget.isVisible(); click(x.toggle,QPoint(20,10)); settle(); v2=x.contentWidget.isVisible(); click(x.toggle,QPoint(20,10)); settle(); print('section',s,v,v2,x.contentWidget.isVisible(), x.content[:150].replace('\n',' '))
  # link click
  l=sec(D,'Details').contentLabel; 
  def clickLink(l,n=0):
    hits=[]
    for y in range(2,l.height(),6):
      for x in range(2,l.width(),8):
        QTest.mouseMove(l,QPoint(x,y))
        if l.cursor().shape()==Qt.PointingHandCursor:
          if not hits or y-hits[-1][1]>8: hits.append((x,y))
          break
    print('  link spots',hits); click(l,QPoint(*hits[n]))
  clickLink(l); settle(); print('link->',D.data['name'],D.context.origin); 
  table(w,'measurement',comm,'simple.png'); um=sec(D,'User Metadata'); CALLS.clear(); print('png meta',um.content[:200]); clickLink(um.contentLabel); print('PURL',CALLS[:1])
  # relationship
  table(w,'measurement',comm,'simple.csv'); x=sec(D,'Relationships'); click(x.toggle,QPoint(20,10)); settle()
  print('expanded',x.contentWidget.isVisible(),names(R),lines(R)); shot(D,'details_rel')
  for v in (1,3,10): R.depthSpinBox.setFocus(); R.depthSpinBox.selectAll(); QTest.keyClicks(R.depthSpinBox,str(v)); QTest.keyClick(R.depthSpinBox,Qt.Key_Return); settle(); print('levels',v,len(names(R)),lines(R))
  R.depthSpinBox.setValue(2); R.neighboursSpinBox.selectAll(); QTest.keyClicks(R.neighboursSpinBox,'1'); QTest.keyClick(R.neighboursSpinBox,Qt.Key_Return); settle(); print('neighb 1',names(R),lines(R)); R.neighboursSpinBox.setValue(50)
  click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); settle(); print('no hierarchy',R.showHierarchy.isChecked(),names(R),lines(R))
  click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); click(R.showLinks,QPoint(8,R.showLinks.height()//2)); settle(); print('no links',R.showLinks.isChecked(),names(R),lines(R))
  click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); settle(); print('neither',names(R)); 
  click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); click(R.showLinks,QPoint(8,R.showLinks.height()//2)); settle()
  # click a node
  nd=next(i for i in R.scene.items() if isinstance(i,NodeItem) and i.toolTip()!='simple.csv'); before=R.view.mapToScene(R.view.viewport().rect().center()); click(R.view.viewport(),R.view.mapFromScene(nd.scenePos())); settle(); c=R.view.mapToScene(R.view.viewport().rect().center())
  print('node click',nd.toolTip(),nd.scenePos(),'center',before,'->',c,'details',D.data['name'],'zoom',R.view.transform().m11())
  # switching: root follows, section stays open, refresh after new link
  table(w,'sample',comm,'Example sample'); print('switch',x.contentWidget.isVisible(),R.rootID==nid('Example sample'),names(R)[:9]); 
  table(w,'workflow',comm,'procedure.md'); print('proc',names(R)); tree(w,comm,nid('Data files')); print('folder',names(R)); table(w,'x0',comm,'PASTAs Example Project'); print('proj',len(names(R)))
  finish(comm,w)
if __name__=='__main__': main()
