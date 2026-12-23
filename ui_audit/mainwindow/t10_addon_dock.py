from common import *
import json
def cfg(): return json.loads((HOME/'.pastaELN.json').read_text())
def main():
  comm,w=start(); store=[]; msg(store); docks={d.objectName():d for d in w.findChildren(__import__('PySide6.QtWidgets',fromlist=['QDockWidget']).QDockWidget)}
  # extractor test: cancel, then a file
  n=len(ERRORS); trig(w,'Test extraction from a file'); wait(ms=2500); print('CANCELLED extractor test ->', store, ERRORS[n:], 'wait', comm.waitDialog.isVisible()); store.clear()
  f=next(DATA.rglob('simple.png')); FILES.append((str(f),'')); 
  trig(w,'Test extraction from a file'); wait(lambda: store); print('test file', store[0][0], store[0][1][:300]); settle()
  # dock sizes
  print('docks', {k:(d.isVisible(), d.width()) for k,d in docks.items()})
  w.resizeDocks([docks['sidebarDock']],[430],Qt.Horizontal); settle(); print('sidebar', docks['sidebarDock'].width())
  # details appears on selection and closes on tab change
  p=w.body.tabWidget.widget(0); ix=p.tree.model().index(0,0); click_cell(p.tree,ix); settle(); print('details visible', docks['detailsDock'].isVisible())
  bar=w.body.tabWidget.tabBar(); click(bar,bar.tabRect(1).center()); settle(); print('after tab', docks['detailsDock'].isVisible())
  click(bar,bar.tabRect(0).center()); settle(); print('home', docks['detailsDock'].isVisible())
  # hide via saved config: exit menu
  trig(w,'Exit'); settle(); print('exit visible', w.isVisible(), 'dockState saved', len(cfg()['uiState']['dockState']), 'thread', None)
  comm,w=open_app(); d2=w.findChild(type(docks['sidebarDock']),'sidebarDock'); print('restart sidebar', d2.width()); 
  # update add-on list
  import pasta_eln.addons
  addon=Path(cfg()['projectGroups']['research']['addOnDir']); print('addOnDir', addon, addon.exists())
  before=cfg()['projectGroups']['research'].get('addOns')
  c=cfg(); c['projectGroups']['research']['addOns']={'extractors':{}}; (HOME/'.pastaELN.json').write_text(json.dumps(c))
  store.clear(); trig(w,'Update add-on list'); wait(lambda: any(x[0]=='os.execv' for x in CALLS),20)
  after=cfg()['projectGroups']['research']['addOns']; print('update', [s[0] for s in store], store[0][1][:200] if store else '', {k:len(v) for k,v in after.items()}, 'same as before', after==before, [c for c in CALLS if 'pip' in str(c)][:3], CALLS[-1][0])
  finish(comm,w)
if __name__=='__main__': main()
