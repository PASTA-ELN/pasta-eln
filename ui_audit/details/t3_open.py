from common import *
from pasta_eln.ui.main_window import MainWindow
def main():
  comm,w,D=setup(); auto()
  for dt,n in [('measurement','simple.csv'),('workflow/procedure','Example_SOP.md'),('x1','Data files'),('x0','PASTAs Example Project')]:
    table(w,dt,comm,n)
    for e in entries(D.openMenu):
      if e.startswith('Open'): CALLS.clear(); pick(D.openMenu,e); settle(); print(n,e,CALLS)
  # two locations
  for part in ['simple.png']:
    i=nid('simple.png')
    for sp in [nid('Data files'),nid('This is another example task')]:
      tree(w,comm,i,sp); CALLS.clear(); pick(D.openMenu,'Open file in another application'); print(CALLS, D.titleLabel.toolTip()[-170:], )
  # missing file
  table(w,'measurement',comm,'simple.csv'); f=DATA/'PastasExampleProject/002_DataFiles/simple.csv'; f.rename(f.with_suffix('.x'))
  print('missing', entries(D.openMenu)); 
  pick(D.actionsMenu,'Save image'); print('   ',dlg(3000))
  pick(D.actionsMenu,'Test extraction'); print('   ',dlg(3000))
  f.with_suffix('.x').rename(f)
  pick(D.openMenu,'Open file in another application'); print(dlg())
  w2=D.width()
  # edit
  from pasta_eln.ui.form.form import Form
  for dt,n in [('measurement','simple.csv'),('sample','Example sample'),('x1','Data files'),('x0','PASTAs Example Project')]:
    table(w,dt,comm,n)
    def h(d): print('  form',type(d).__name__,d.doc.get('name'),d.doc.get('id')==nid(n)); d.lineEdit_name.setText('') if False else None; d.reject()
    on_modal(h,Form); click(D.editButton); settle()
  # edit + save visible in Details
  table(w,'sample',comm,'Example sample')
  def h(d):
    d.textEdit_comment.setPlainText('NEW COMMENT 42'); next(b for b in d.findChildren(QPushButton) if b.text().replace('&','')=='Save').click()
  on_modal(h,Form); click(D.editButton); wait(ms=1000)
  print('comment db',db("select comment from main where name='Example sample'"),'details shows', any('NEW COMMENT 42' in l.text() for l in D.findChildren(QLabel)))
  # close details
  pick(D.actionsMenu,'Close details'); settle(); print('closed',D.isVisible(), D.docID)
  tree(w,comm,nid('simple.csv')); print('reopen',D.isVisible()); pick(D.actionsMenu,'Close details'); settle(); print('closed',D.isVisible())
  p=body(w).widget(0); i=treeIdx(p.tree,nid('simple.csv')); click(p.tree.viewport(),p.tree.visualRect(i).center()); settle(); print('click same after close -> visible',D.isVisible())
  finish(comm,w)
if __name__=='__main__': main()
