from common import *
from t11_rel import sec
from pasta_eln.ui.form.form import Form
def main():
  comm,w,D=setup(); auto()
  pic=lambda: (D.contentPreviewW.isVisible(), D.contentText is not None and D.contentText.toPlainText()[:40])
  for dt,n in [('measurement','simple.csv'),('workflow/procedure','Example_SOP.md'),('sample','Example sample'),('measurement','simple.png'),('workflow','worklog.log')]:
    table(w,dt,comm,n); print(n,'preview',pic(),'title',D.titleLabel.text()[:80],'|',D.titleLabel.toolTip()[:120]); shot(D,'details_pv_'+n[:6])
    v=sec(D,'Relationships').contentWidget.isVisible()
  # edit on item, then Edit after rerun replaced the ID
  (DATA/'PastasExampleProject/002_DataFiles/simple.png').write_bytes(b'x'); table(w,'measurement',comm,'simple.png'); 
  pick(D.actionsMenu,'Rerun extractors'); dlg(3000); ERRORS.clear(); print('pane docID in db',db('select count(*) from main where id=?',(D.docID,)))
  seen=[]
  def h(d): seen.append((d.doc.get('name'),[b.text() for b in d.findChildren(QPushButton)][:4])); d.reject()
  on_modal(h,Form); click(D.editButton); wait(ms=800); print('Edit after ID replaced',seen,ERRORS[-2:])
  # stale details: pane after recipe-less rerun of a file that changed on disk
  f=DATA/'PastasExampleProject/002_DataFiles/simple.csv'; f.write_text('a,b\n0,1\n1,77\n2,5\n3,4\n')
  table(w,'measurement',comm,'simple.csv'); g=lambda: 'max 77' if '77' in sec(D,'User Metadata').content else 'old values'
  pick(D.actionsMenu,'Rerun extractors'); dlg(3000); print('db',db("select value from properties where key='metaUser.maximumYData' and id=?",(nid('simple.csv'),)),'pane',g()); table(w,'measurement',comm,'simple.csv'); print('after reselecting',g())
  finish(comm,w)
if __name__=='__main__': main()
