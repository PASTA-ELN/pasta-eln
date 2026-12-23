from common import *
from pasta_eln.ui.details.add_attachment_dialog import AddAttachmentDialog
from pasta_eln.ui.details.details_hier_item import DetailsHierItem
from pasta_eln.ui.details.relationship_view import RelationshipView
from PySide6.QtTest import QTest
def att(): return [(r[1],r[2][:19],r[3][:6],r[4],r[5]) for r in db("select * from attachments order by date")]
def lab(w,rem,cancel=False,item=None):
  def h(d):
    print('  dlg loc',[d.location.itemText(i) for i in range(d.location.count())],'items',[d.item.itemText(i) for i in range(d.item.count())],'ok',d.buttons.button(d.buttons.StandardButton.Ok).isEnabled())
    QTest.keyClicks(d.remark,rem)
    (d.buttons.button(d.buttons.StandardButton.Cancel) if cancel else d.buttons.button(d.buttons.StandardButton.Ok)).click()
  return h
def heads(D): return [(s.toggle.text(),s.contentWidget.isVisible(),s.content) for s in D.attachmentSection.findChildren(DetailsHierItem)] if D.attachmentSection else None
def add(D): return next(b for b in D.findChildren(QPushButton) if b.text()=='Add attachment')
def main():
  comm,w,D=setup(); auto()
  comm.configuration['GUI']['detailsLevel']='Advanced'
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[nid('PASTAs Example Project')],'docType':'device/extension','doc':{'name':'Sensor 2'}}); wait(ms=600)
  table(w,'device',comm,'Big instrument'); print(heads(D)); a0=att(); print(a0)
  on_modal(lab(w,'x',True),AddAttachmentDialog); click(add(D)); settle(); print('cancel unchanged',att()==a0)
  on_modal(lab(w,' my remark '),AddAttachmentDialog); click(add(D)); wait(ms=800); print('added',[x for x in att() if x not in a0]); print(heads(D))
  # expand location, follow link
  s=D.attachmentSection.findChildren(DetailsHierItem)[0]; click(s.toggle,QPoint(10,10)); settle(); print('expanded',s.contentWidget.isVisible()); shot(D,'details_attach')
  # really click on the link: search the label
  def clickLink(l,D,start='d-'):
    from PySide6.QtCore import QEvent
    for y in range(2,l.height(),6):
      for x in range(2,l.width(),12):
        QTest.mouseMove(l,QPoint(x,y))
        if l.cursor().shape()==Qt.PointingHandCursor: click(l,QPoint(x,y)); return (x,y)
  print('link clicked at',clickLink(s.contentLabel,D)); settle(); print('-> details',D.data['name'],entries(D.openMenu)); print('attachment section for sensor',heads(D))
  pick(D.openMenu,'View in project'); wait(ms=800); print('link->project', body(w).tabText(body(w).currentIndex()),D.isVisible(),D.data['name'])
  table(w,'device',comm,'Big instrument')
  # adding twice, switch to restart
  on_modal(lab(w,''),AddAttachmentDialog); click(add(D)); wait(ms=800); print('n',len(att()),heads(D)[0][2][:150])
  close_app(comm,w); comm,w=open_app(); D=w.body.detailsW; comm.configuration['GUI']['detailsLevel']='Advanced'
  table(w,'device',comm,'Big instrument'); print('after restart',heads(D)[0][0],len(att()))
  finish(comm,w)
if __name__=='__main__': main()
