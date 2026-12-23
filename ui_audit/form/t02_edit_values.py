from prep import *
def main():
  comm,w=start2([prop(S,'.thick','5','um'),prop(S,'metaUser.speed','7','m/s'),prop(S,'geometry.length','9','cm'),prop(S,'a.b.c','deep',''),
     prop(P,'.x1','1','')])
  t=auto()
  print('A) nothing edited, unit in properties')
  a=rec(S)
  def f(d):
    print([ (l.text()) for l in d.findChildren(QLabel) if l.isVisibleTo(d)]); shot(d,'form_sample'); save(d)
  opened(comm,{'id':S},f); wait(ms=300); print(diff(a,rec(S)))
  print('B) edit one of every kind')
  a=rec(S)
  def f(d):
    typ(el(d,'geometry.height'),'44'); typ(el(d,'.chemistry'),"Al2O3 'x' \u00b5m"); el(d,'comment').selectAll(); QTest.keyClicks(el(d,'comment'),"it's **new**"); typ(el(d,'name'),'Renamed sample'); save(d)
  opened(comm,{'id':S},f); wait(ms=300); print(diff(a,rec(S)))
  opened(comm,{'id':S},lambda d:(print('reopen',[(k,el(d,k).text()) for k in ('name','.chemistry','geometry.height')],el(d,'comment').toPlainText()),click(d.cancelBtn)))
  print('C) empty a value'); a=rec(S)
  opened(comm,{'id':S},lambda d:(typ(el(d,'geometry.height'),''),save(d))); wait(ms=300); print(diff(a,rec(S)))
  print('D) empty name'); a=rec(S)
  def f(d): typ(el(d,'name'),''); save(d); wait(ms=400); print('still open',d.isVisible(), 'autosave timer',d.checkThreadTimer.isActive()); click(d.cancelBtn)
  opened(comm,{'id':S},f,1500); print(diff(a,rec(S)))
  print('E) qr codes edit'); a=rec(S)
  opened(comm,{'id':S},lambda d:(typ(el(d,'.qrCodes'),'111 222'),save(d))); wait(ms=300); print(diff(a,rec(S)))
  print('F) project status + name + objective'); a=rec(P)
  def f(d):
    print('status choices',[el(d,'.status').itemText(i) for i in range(el(d,'.status').count())]); el(d,'.status').setFocus(); QTest.keyClick(el(d,'.status'),Qt.Key_Down); typ(el(d,'name'),'New proj name'); QTest.keyClick(d,Qt.Key_Return,Qt.ControlModifier); wait(ms=100); print('visible after ctrl+return',d.isVisible());
    if d.isVisible(): save(d)
  opened(comm,{'id':P},f); wait(ms=500); print(diff(a,rec(P))); print(sorted(p.name for p in DATA.iterdir()), db('SELECT path FROM branches'))
  finish(comm,w)
if __name__=='__main__': main()
