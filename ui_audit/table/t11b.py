from tlib import *
from pasta_eln.ui.table.table_header import TableHeader
def main():
  comm,w,pid,t=go(True,'sample')
  def dup(d): d.propertyGroup.setCurrentIndex(0); d.propertyName.showPopup(); wait(ms=100); QTest.keyClick(d.propertyName.view(),Qt.Key_Return); wait(ms=100); btn(d,'Save').click()
  on_modal(dup,TableHeader); menu(t.moreMenu,'Select list columns'); settle()
  def tryit(tag,f):
    n=len(ERRORS)
    try: f(); settle()
    except Exception as e: print(tag,'EXC',repr(e)[:150])
    print(tag,names(t),[x[-160:] for x in ERRORS[n:]][:2])
  tryit('filter add',lambda: menu(t.viewMenu,'Add filter'))
  tryit('filter col',lambda: t.filterRows[0].column.setCurrentText('chemistry')); tryit('filter text',lambda: QTest.keyClicks(t.filterRows[0].text,'20'))
  tryit('filter rm',lambda: click(t.filterRows[0].removeButton))
  tryit('sort',lambda: sortBy(t,'chemistry'))
  tryit('add zulu',lambda: (addSamples(comm,pid,[('zulu','5')]),t.refresh()))
  finish(comm,w)
if __name__=='__main__': main()
