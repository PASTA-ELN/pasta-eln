from harness import *
def main():
  import pasta_eln; print(pasta_eln.__file__)
  comm,w=start()
  from pasta_eln.ui.data_hierarchy.editor import SchemeEditor
  print('docs', db('SELECT count(*) FROM main'), 'cards', w.sidebar.projectListL.count())
  q=lambda: db("SELECT DISTINCT class FROM docTypeSchema WHERE docType='sample'")
  print(q())
  def edit(d):
    d.selectDocType.setCurrentIndex(d.selectDocType.findData('sample')); settle()
    i=[d.tabW.tabText(k) for k in range(d.tabW.count())].index('geometry')
    answer(); d.tabW.tabBar().tabButton(i,d.tabW.tabBar().ButtonPosition.RightSide).click(); settle()
    next(b for b in d.findChildren(QWidget) if hasattr(b,'text') and callable(b.text) and b.text()=='Save').click()
  on_modal(edit,SchemeEditor); next(a for a in w.findChildren(QAction) if 'Item type editor' in a.text()).trigger(); settle()
  print('after delete', q()); close_app(comm,w)
  comm,w=open_app(); print('after restart', q()); shot(w,'selftest')
  finish(comm,w)
if __name__ == '__main__': main()
