from tlib import *
CAP=[]
def main():
  comm,w,pid,t=goAddons()
  print('addons',[a.text() for a in t.tableAddOnMenu.actions()],t.tableAddOnMenu.isEnabled(),comm.addOnPath)
  import pasta_eln.ui.table.table as T
  orig=T.callAddOn; real=[True]
  def cap(n,c,d,wd): CAP.append((n,d.copy())); return orig(n,c,d,wd) if real[0] else None
  T.callAddOn=cap                      # spy: records the data an add-on receives, then calls it
  def names_for(d): return [(db('SELECT name FROM main WHERE id=?',(i,))[0][0],n) for i,n in zip(d.docID,d['name'])]
  real[0]=False
  menu(t.tableAddOnMenu,'metadata'); print('unsorted (real,passed)',names_for(CAP[-1][1]))
  sortBy(t,'name'); menu(t.tableAddOnMenu,'metadata'); print('sorted (real,passed)',names_for(CAP[-1][1]))
  select(t,'alpha'); menu(t.tableAddOnMenu,'metadata'); print('sorted, alpha selected',names_for(CAP[-1][1]),CAP[-1][1].values.tolist())
  menu(t.viewMenu,'Add filter'); QTest.keyClicks(t.filterRows[0].text,'l'); settle(); menu(t.tableAddOnMenu,'metadata'); print('filter+sort',names_for(CAP[-1][1]))
  click(t.filterRows[0].removeButton); settle(); real[0]=True
  def dlg(d): 
    shot(d,'table_addon_meta'); ax=d.graph.axes; print(d.windowTitle(),[d.xAxisCB.itemText(i) for i in range(d.xAxisCB.count())],[(l.get_xdata().tolist(),l.get_label()) for l in ax.lines])
    d.typeCB.setCurrentText('Histogram'); print('hist',len(ax.patches),d.rowYW.isVisible(),ax.get_ylabel()); 
    for s in ('Cumulative distribution','Distribution'): d.subtypeCB.setCurrentText(s); print(s,ax.get_ylabel())
    d.typeCB.setCurrentText('X-Y plot'); d.subtypeCB.setCurrentText('Lines'); print(d.rowYW.isVisible(),[l.get_marker() for l in ax.lines])
    for a in 'xy':
      for s,v in (('Min','1'),('Max','50'),('Label','lab'+a)): getattr(d,f'{a}Axis{s}').setText(v)
    d.cAxisLabel.setText('leg'); d.cAxisCB.setCurrentText('comment'); print(ax.get_xlim(),ax.get_ylim(),ax.get_xlabel(),ax.get_ylabel(),ax.get_legend().get_title().get_text(),ax.get_legend().get_texts()[0].get_text()); btn(d,'Close').click()
  from pasta_eln.addons import loadNamedModule
  from pathlib import Path
  answer(QMessageBox.StandardButton.Ok); menu(t.tableAddOnMenu,'metadata'); settle(); print('one numeric column:',CALLS[-1])
  from pasta_eln.backend_worker.worker import Task
  comm.uiRequestTask.emit(Task.SEND_TBL_COLUMN,{'docType':'sample','newList':['name','tags','.chemistry','geometry.height','comment']})
  for i,n in enumerate(['alpha','bravo','charlie','delta']): comm.uiRequestTask.emit(Task.EDIT_DOC,{'doc':{'id':db('SELECT id FROM main WHERE name=?',(n,))[0][0],'geometry':{'height':str(i*i+1)}},'newProjID':[]})
  settle(); t.refresh(); settle(); print([[t.table.model().index(r,c).data() for c in range(1,6)] for r in range(5)])
  answer(QMessageBox.StandardButton.Ok); menu(t.tableAddOnMenu,'metadata'); settle(); print('two numeric columns:',CALLS[-1])
  # look at the remaining controls: skip the refresh while x==y, which a user cannot do
  mod=loadNamedModule(Path(comm.addOnPath),'table_plot'); o=mod.DataAnalyse.refresh
  mod.DataAnalyse.refresh=lambda self,*a: None if self.xAxisCB.currentText()==self.yAxisCB.currentText() and self.typeCB.currentText()=='X-Y plot' else o(self)
  df=CAP[-1][1].copy(); from PySide6.QtCore import QTimer
  def dlg2(d): d.yAxisCB.setCurrentIndex(1); d.cAxisCB.setCurrentText('comment'); dlg(d)
  on_modal(dlg2,QDialog); mod.main(comm,df,t); settle()
  # Analyze data with measurements
  t=tab(w,'measurement'); real[0]=True; print(names(t))
  def d2(d):
    ax=d.graph.axes; print('ANALYSE',[d.rightW.item(i,0).text() for i in range(d.rightW.rowCount())],len(d.data),d.columns,[l.get_label() for l in ax.lines]); shot(d,'table_addon_data')
    d.yAxisCB.setCurrentIndex(1)
    for i in range(d.rightW.rowCount()):
      d.rightW.item(i,0).setCheckState(Qt.Unchecked); d.refresh(); print('unchecked',d.rightW.item(i,0).text(),'lines',[l.get_label() for l in ax.lines]); d.rightW.item(i,0).setCheckState(Qt.Checked)
    d.xAxisMax.setText('2'); d.refresh(); print('only xmax=2 ->',ax.get_xlim()); d.yAxisMin.setText('0.5'); d.refresh(); print('only ymin ->',ax.get_ylim()); d.xAxisMin.setText('0'); print('with xmin',ax.get_xlim(),ax.get_ylim()); btn(d,'Close').click()
  select(t,'simple.csv'); on_modal(d2,QDialog); menu(t.tableAddOnMenu,'Analyze data'); settle()
  select(t,'simple.csv','simple.png'); print('both'); on_modal(d2,QDialog); menu(t.tableAddOnMenu,'Analyze data'); settle()
  finish(comm,w)
if __name__=='__main__': main()
