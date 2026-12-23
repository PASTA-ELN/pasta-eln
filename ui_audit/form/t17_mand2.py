from prep import *
def main():
  m=lambda dt,n:("UPDATE docTypeSchema SET mandatory='T' WHERE docType=? AND name=?",(dt,n))
  D='d-6aeed3fdb2c04b20a68556e162e46106'
  comm,w=start2([m('sample','chemistry'),m('sample','height'),("UPDATE docTypeSchema SET list='x0' WHERE docType='device' AND name='vendor'",()),("UPDATE properties SET value=? WHERE id=? AND key='.vendor'",(P,D))]); t=auto()
  a=rec(S); opened(comm,{'id':S},lambda d:(typ(el(d,'.chemistry'),''),typ(el(d,'geometry.height'),''),save(d),wait(ms=400),print('open after save with empty mandatory',d.isVisible()),d.isVisible() and click(d.cancelBtn)),1500); wait(ms=200); print(diff(a,rec(S)),CALLS)
  a=rec(D); print('vendor before',a['p:.vendor']); opened(comm,{'id':D},lambda d:(print('choices',el(d,'.vendor').count()),save(d))); wait(ms=300); print('vendor after',rec(D).get('p:.vendor'))
  print('### device reopened after attachments junk'); print(len([k for k in rec(D) if '_attach' in k])); opened(comm,{'id':D},lambda d:(print(keys(d)),save(d))); wait(ms=300); print(len([k for k in rec(D) if '_attach' in k]))
  print('### history + show all after edit')
  def f(d): more(d,'Show all fields'); wait(ms=700); click(d.cancelBtn)
  CALLS.clear(); opened(comm,{'id':S},f,1800); print(str(CALLS)[-500:])
  print('### spell underline')
  def f(d): e=el(d,'comment'); e.setFocus(); e.selectAll(); QTest.keyClicks(e,'a mesurement here'); wait(ms=200); print([(r.start,r.length) for r in e.document().firstBlock().layout().formats()]); e.setPlainText('uno'); click(d.cancelBtn)
  opened(comm,{'id':S},f)
  print('### hidden item keeps hidden'); from pasta_eln.backend_worker.worker import Task
  comm.uiRequestTask.emit(Task.HIDE_SHOW,{'docID':S}); wait(ms=300); a=rec(S); print(a['branch0'])
  opened(comm,{'id':S},lambda d:(print('label',d.visibilityText.text()),typ(el(d,'.chemistry'),'h'),save(d))); wait(ms=300); print(diff(a,rec(S)))
  finish(comm,w)
if __name__=='__main__': main()
