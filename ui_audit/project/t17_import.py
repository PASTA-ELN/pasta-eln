from pcommon import *
def pick(label_index=None,cancel=False,label=None):
  def h(d):
    from PySide6.QtWidgets import QComboBox
    c=d.findChild(QComboBox); labs=[c.itemText(i) for i in range(c.count())]; print('  labels',labs,'default',c.currentText())
    if label_index is not None: c.setCurrentIndex(label_index)
    btn(d,'Cancel' if cancel else 'OK').click()
  on_modal(h,QInputDialog)
def imp(w,files): FILES.append(([str(f) for f in files],'')); [a for a in w.projectActions if 'Import files' in a.text()][0].trigger(); settle()
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A='This is an example task'
  ext=TMP/'ext'; ext.mkdir(); [(ext/f'f{i}.txt').write_text(f'content {i}') for i in range(6)]
  pick(cancel=True); imp(w,[ext/'f0.txt']); wait(ms=500); print('cancel',REPORTS)
  pick(); reported(lambda: imp(w,[ext/'f0.txt',ext/'f1.txt'])); print(br('f0.txt'))
  click(tree(w).viewport(),tree(w).visualRect(find(w,A)).topLeft()+QPoint(60,12)); settle(); pick(); reported(lambda: imp(w,[ext/'f2.txt'])); print('selected folder is default',br('f2.txt')[0][:2])
  print('### two folders with the same name'); 
  for i in range(2): save_as('Data'); context(w,A,'Add child folder'); wait(ms=500)
  print([x[:2] for x in br('Data')]); 
  pick(cancel=True); imp(w,[ext/'f3.txt'])
  reopen(w,comm); 
  pick(3); reported(lambda: imp(w,[ext/'f3.txt'])); print('picked 2nd Data ->',br('f3.txt')[0][:2])
  finish(comm,w)
if __name__=='__main__': main()
