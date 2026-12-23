from harness import *
from PySide6.QtWidgets import QTextBrowser
from pasta_eln.ui.message_dialog import MessageDialog
def main():
  comm,w=start()
  from pasta_eln.ui.table.table import TableView
  q=lambda: db("SELECT id,name,type FROM main WHERE type LIKE 'x1%' OR type='-'")
  before=q(); print('before',before)
  menu(w.viewMenu,'Folders'); settle(); settle()
  t=next(t for t in w.findChildren(TableView) if t.docType=='x1' and t.isVisible())
  m=t.table.model(); print('rows',m.rowCount()); t.table.selectRow(0); settle()
  acts=[a.text() for a in t.actionMenu.actions() if a.isVisible()]; print(acts)
  on_modal(lambda d:(print('REPORT',[x.toPlainText() for x in d.findChildren(QTextBrowser)]),d.reject()),MessageDialog)
  menu(t.actionMenu,next(a for a in acts if 'xtractor' in a)); settle(); wait(ms=2000)
  after=q(); print('after',after); print('lost',set(before)-set(after),'new',set(after)-set(before))
  finish(comm,w)
if __name__=='__main__': main()
