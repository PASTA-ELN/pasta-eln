from common import *
import json
def cfg(): return json.loads((HOME/'.pastaELN.json').read_text())
def setname(f,name):
  import PySide6.QtWidgets as Q
  e=[e for e in f.findChildren(Q.QLineEdit) if e.isVisibleTo(f)][0]; e.clear(); QTest.keyClicks(e,name)
def newproj(w, name, btn='Save'):
  from pasta_eln.ui.form.form import Form
  def h(f):
    if name is None: 
      b=next(b for b in f.findChildren(QWidget) if hasattr(b,'text') and callable(b.text) and b.text()=='Cancel'); click(b); return
    f.allUserElementsFix(name) if 0 else setname(f,name)
    names=[b.text() for b in f.findChildren(QWidget) if hasattr(b,'text') and callable(b.text) and b.text()]
    b=next(b for b in f.findChildren(QWidget) if hasattr(b,'text') and callable(b.text) and b.text()==btn); click(b)
  on_modal(h, Form); click(w.sidebar.newProjectBtn); settle(); settle()
def main():
  comm,w=start()
  newproj(w,None); print('cancel', cardinfo(w), len(db("select id from main where type='x0'")), tabs(w)[1])
  newproj(w,'AAA first'); print('new', cardinfo(w), db("select name from main where type='x0'"), tabs(w)[1], w.body.tabWidget.widget(0).docProj.get('name'))
  newproj(w,'BBB second'); print('new2', cardinfo(w), [p.name for p in DATA.iterdir()])
  # click a card
  c=[c for c in cards(w) if c.project['name'].startswith('AAA')][0]; click(c); settle()
  print('click card', cardinfo(w), w.body.tabWidget.widget(0).docProj['name'], comm.projectID==w.body.tabWidget.widget(0).projID)
  # click on title label area, as a user would
  c=[c for c in cards(w) if c.project['name'].startswith('BBB')][0]
  QTest.mouseClick(w.windowHandle(), Qt.LeftButton, Qt.NoModifier, c.titleLabel.mapTo(w, c.titleLabel.rect().center())); settle()
  print('click label', cardinfo(w), w.body.tabWidget.widget(0).docProj['name'])
  # hide via project view menu
  p=w.body.tabWidget.widget(0); menu(p.btnVisibility.menu(),'Hide project'); settle()
  print('hidden BBB', cardinfo(w), [c.titleLabel.text() for c in cards(w)], db("select show from branches where id=?",(p.projID,)), 'cfg', cfg()['uiState']['showHiddenProjects'])
  click(w.sidebar.showHiddenBtn); settle(); print('toggle off, active stays', cardinfo(w), cfg()['uiState']['showHiddenProjects'])
  c=[c for c in cards(w) if c.project['name'].startswith('AAA')][0]; click(c); settle(); print('switch away', cardinfo(w))
  trig(w,'Measurements'); settle(); print('list', cardinfo(w))
  close_app(comm,w); comm,w=open_app(); print('restart hidden off', cardinfo(w), w.body.tabWidget.widget(0).docProj['name'])
  click(w.sidebar.showHiddenBtn); settle(); print('toggle on', cardinfo(w), cfg()['uiState']['showHiddenProjects'])
  click(w.sidebar.showHiddenBtn); settle(); print('toggle off', cardinfo(w))
  # x0 list
  trig(w,'Projects'); settle(); t=w.body.tabWidget.currentWidget()
  print('x0 list rows', len(t.data), t.showHiddenAction.text(), cardinfo(w))
  menu(t.viewMenu,'hidden items'); settle(); print('x0 list after', t.showHiddenAction.text(), 'rows', len(t.data), list(t.data['name']), list(t.data['show']))
  s=w.body.tabWidget; trig(w,'Folders'); settle(); trig(w,'Projects'); settle(); print('x0 revisited', t.showHiddenAction.text(), 'rows', len(t.data))
  # double click row opens project
  row=[i for i in range(t.table.model().rowCount()) if t.table.model().documentIds[i]==db("select id from main where name='AAA first'")[0][0]][0]
  ix=t.table.model().index(row,1); click_cell(t.table,ix); QTest.mouseDClick(t.table.viewport(),Qt.LeftButton,Qt.NoModifier,t.table.visualRect(ix).center()); settle()
  print('dbl', tabs(w)[1], cardinfo(w), s.widget(0).docProj['name'])
  # only hidden projects + switched off -> message
  finish(comm,w)
if __name__=='__main__': main()
