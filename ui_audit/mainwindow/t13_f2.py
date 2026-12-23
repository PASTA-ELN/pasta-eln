from common import *
def main():
  comm,w=start(); store=[]; msg(store); T=w.body.tabWidget; bar=T.tabBar(); tasks=[]; comm.uiRequestTask.connect(lambda t,d: tasks.append(t))
  i=[T.tabText(i) for i in range(T.count())].index('Measurements'); click(bar,bar.tabRect(i).center()); settle(); t=T.currentWidget().table
  click_cell(t,t.model().index(0,1)); settle(); w.activateWindow(); print('details for', w.body.detailsW.isVisible())
  for target in (t, w, w.body.detailsW): target.setFocus(); QTest.keyClick(target,Qt.Key_F2); wait(ms=1200)
  print('F2 -> tasks', tasks, 'dialogs', store, 'all QShortcuts/QActions with F2', [x.text() for x in w.findChildren(QAction) if x.shortcut().toString()=='F2'])
  finish(comm,w)
if __name__=='__main__': main()
