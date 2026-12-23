from common import *
import json, itertools
MODE={'state':1,'fail':False}
STORE={'items':{1:{'id':1,'state':1,'metadata':'','related_experiments_links':[],'related_items_links':[]}},'experiments':{}}; CNT=itertools.count(100); LOG=[]
class R:
  def __init__(s,c,j=None,loc=''): s.status_code=c; s._j=j; s.text=json.dumps(j); s.headers={'Location':loc}; s.content=s.text.encode()
  def json(s): return s._j
def server(method,url,**k):
  if MODE['fail']: raise requests.ConnectionError('down')
  if not url.startswith('https://fake.test/api/v2/'): raise requests.ConnectionError('blocked')
  p=url.split('/api/v2/')[1].split('?')[0].split('/'); LOG.append((method,'/'.join(p)))
  if p==['info']: return R(200,{'elabftw_version':'5.2.0'})
  et=p[0]
  if method.upper()=='POST' and len(p)==1: i=next(CNT); STORE[et][i]={'id':i,'state':1,'title':'Untitled','body':'','metadata':None,'tags':None,'uploads':[],'modified_at':'2020-01-01 00:00:00','created_at':'2020-01-01 00:00:00','items_links':[],'experiments_links':[],'related_items_links':[],'related_experiments_links':[],'mainattr_title':None}; return R(201,{},f'{url}/{i}')
  o=STORE[et].get(int(p[1])) if len(p)>1 else None
  if method.upper()=='POST':
    u=next(CNT)
    if p[2]=='uploads': o['uploads'].append({'id':u,'real_name':k['files']['file'][0],'_c':k['files']['file'][1]})
    elif p[2]=='tags': o['tags']='|'.join([x for x in [o['tags'],k['json']['tag']] if x])
    elif p[2]=='items_links' and p[3]=='1': STORE['items'][1]['related_'+et+'_links'].append({'entityid':int(p[1])})
    return R(201,{},f'{url}/{u}')
  if method.upper()=='DELETE':
    if len(p)==4: o['uploads']=[x for x in o['uploads'] if x['id']!=int(p[3])]
    else: STORE[et].pop(int(p[1]))
    return R(204,{})
  if method.upper()=='PATCH':
    if o.get('state')==2: return R(403,{'description':'archived'})
    j=dict(k['json']); 
    if j.get('metadata') is not None: j['metadata']=j['metadata']
    o.update(j); return R(200,{})
  if o is None: return R(200,[]) if len(p)==1 else R(404,{})
  if len(p)==4:
    x=[x for x in o['uploads'] if x['id']==int(p[3])][0]; c=x['_c']
    try: return R(200,json.loads(c))
    except Exception: return R(200,{})
  return R(200,json.loads(json.dumps({q:(v if q!='uploads' else [{y:z for y,z in e.items() if y!='_c'} for e in v]) for q,v in o.items()})))
RESPONDER['http']=server
def main():
  comm,w=start(); store=[]; msg(store)
  def run(t,key=None,ms=1500):
    store.clear(); LOG.clear(); w.activateWindow(); settle()
    trig(w,t) if not key else QTest.keyClick(w,key); wait(lambda: store,12); wait(ms=300)
    print('==',t,key or '', store, 'requests', len(LOG), 'touched', len([l for l in LOG if l[0].upper()=='PATCH']), 'waitvisible', comm.waitDialog.isVisible())
  run('Upload'); run('Upload all')
  close_app(comm,w)
  from pasta_eln.configuration_file import loadConfiguration, saveConfiguration
  c=loadConfiguration(); print(c['projectGroups']['research']['remote'])
  c['projectGroups']['research']['remote']={'url':'https://fake.test/api/v2/','key':'k','config':{'id':1,'canWrite':'{}','canRead':'{}','title':'x'}}; c['develop']=True; import keyring as K, base64; K.set_password('com.github.pasta-eln','configuration-master-key',base64.b64encode(b'1'*32).decode()); saveConfiguration(c)
  comm,w=open_app()
  openmenus(w); print([a for a in allacts(w) if 'Synchronize' in a[0]])
  MODE['fail']=True; run('Upload'); MODE['fail']=False
  STORE['items'][1]['state']=2; run('Upload'); print('   wait dialog text', comm.waitDialog.text.toPlainText()[-300:]); STORE['items'][1]['state']=1
  run('Upload','' or Qt.Key_F5); print('  server entries', len(STORE['items']), len(STORE['experiments']), 'titles', [v.get('title') for v in list(STORE['items'].values())+list(STORE['experiments'].values())][:20])
  print('  externalId', db("select count(*) from main where externalId is null or externalId=''"))
  run('Upload'); run('Upload all')
  sid=db("select id,externalId from main where name='Example sample'")[0]; 
  STORE['items'][int(sid[1])]['title']='Changed on server'; run('Upload'); print('  after: server', STORE['items'][int(sid[1])]['title'], 'client', db('select name from main where id=?',(sid[0],)))
  STORE['items'][int(sid[1])]['title']='Changed on server'
  run('Download'); print('  client', db('select name from main where id=?',(sid[0],)))
  STORE['items'][int(sid[1])]['title']='Changed again'; run('Download',Qt.Key_F4); print('  client', db('select name from main where id=?',(sid[0],)))
  STORE['items'][int(sid[1])]['title']='Third'; run('Smart sync'); print('  client', db('select name from main where id=?',(sid[0],)))
  STORE['items'][int(sid[1])]['title']='Fourth'; run('Download all'); print('  client', db('select name from main where id=?',(sid[0],)))
  STORE['items'][int(sid[1])]['title']='Fifth'; run('Upload all'); print('  server', STORE['items'][int(sid[1])]['title'])
  print('ERR',ERRORS); CALLS.clear(); ERRORS.clear(); finish(comm,w)
if __name__=='__main__': main()
