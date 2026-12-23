from tlib import *
def icons(t): return [(t.gallery.item(i).text(), db('SELECT name FROM main WHERE id=?',(t.gallery.item(i).data(Qt.UserRole),))[0][0], not t.gallery.item(i).icon().isNull()) for i in range(t.gallery.count())]
def main():
  comm,w,pid,t=go(False,'measurement')
  print(names(t),t.galleryAction.isVisible(),tab(w,'sample').galleryAction.isVisible()); t=tab(w,'measurement')
  menu(t.viewMenu,'Gallery'); settle(); print('unsorted',icons(t),t.table.isVisible(),t.gallery.isVisible()); shot(w,'table_gallery'); menu(t.viewMenu,'Gallery'); settle(); print('back',t.table.isVisible(),t.gallery.isVisible())
  sortBy(t,'name'); print(names(t)); 
  if names(t)==[x[0] for x in icons(t)]: sortBy(t,'name'); print(names(t))
  menu(t.viewMenu,'Gallery'); settle(); print('sorted (label,real item)',icons(t)); shot(w,'table_gallery_sorted')
  det=[]; comm.changeDetails.connect(lambda c: det.append(c.docID))
  g=t.gallery; click(g.viewport(),g.visualItemRect(g.item(0)).center()); settle(); print('label clicked',g.item(0).text(),'details',db('SELECT name FROM main WHERE id=?',(det[-1],))); print('details widget',[l.text() for l in w.findChildren(type(__import__('PySide6.QtWidgets',fromlist=['QLabel']).QLabel())) if '.png' in l.text() or '.csv' in l.text()][:4])
  menu(t.actionMenu,'Toggle selection'); print('toggle',len(g.selectedItems())); menu(t.actionMenu,'Toggle selection'); print('toggle',len(g.selectedItems()))
  # gallery with one selected -> toggle
  click(g.viewport(),g.visualItemRect(g.item(0)).center()); menu(t.actionMenu,'Toggle selection'); print('toggle from 1 of 2',[i.text() for i in g.selectedItems()])
  # delete in gallery the item labelled first
  g.clearSelection(); lab=g.item(0).text(); click(g.viewport(),g.visualItemRect(g.item(0)).center()); answer(); menu(t.actionMenu,'Remove selected'); settle(); print('removed label',lab,'remaining',db("SELECT name FROM main WHERE type LIKE 'measurement%'"),icons(t),'gallery',g.isVisible())
  finish(comm,w)
if __name__=='__main__': main()
