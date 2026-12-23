from tlib import *
from pasta_eln.ui.table.table_header import TableHeader
import zipfile, json
def main():
  comm,w,pid,t=go(True,'sample')
  def dup(d): d.propertyGroup.setCurrentIndex(0); d.propertyName.showPopup(); wait(ms=100); QTest.keyClick(d.propertyName.view(),Qt.Key_Return); wait(ms=100); btn(d,'Save').click()
  # ELN export with sort + filter
  sortBy(t,'name',2); menu(t.viewMenu,'Add filter'); QTest.keyClicks(t.filterRows[0].text,'l'); settle(); print(names(t)); select(t,'charlie'); out=TMP/'x.eln'
  FILES.append(('','')); menu(t.actionMenu,'Export selected'); settle(); print('cancel ok',out.exists())
  FILES.append((str(out),'')); msg('eln'); menu(t.actionMenu,'Export selected'); settle(); settle()
  z=zipfile.ZipFile(out); print(z.namelist()[:12]); j=json.loads(z.read(next(n for n in z.namelist() if n.endswith('ro-crate-metadata.json')))); print([x.get('name') for x in j['@graph'] if x.get('@type')=='Dataset'])
  FILES.append((str(TMP/'noext'),'')); msg('eln2'); menu(t.actionMenu,'Export selected'); settle(); settle(); print('noext',[p.name for p in TMP.iterdir()])
  click(t.filterRows[0].removeButton); settle()
  on_modal(dup,TableHeader); menu(t.moreMenu,'Select list columns'); settle()
  print('sort on dup'); n=len(ERRORS); sortBy(t,'chemistry'); settle(); print('sorted?',names(t),ERRORS[n:][:1]); n=len(ERRORS)
  menu(t.viewMenu,'Add filter'); t.filterRows[0].column.setCurrentText('chemistry'); settle(); t.filterRows[0].text.setText('20'); settle(); print('filter on dup',names(t),[e[-300:] for e in ERRORS[n:]][:2]); shot(w,'table_dupsort')
  finish(comm,w)
if __name__=='__main__': main()
