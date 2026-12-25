"""Versioned, authenticated local API."""
import json,re
import studio,engine as e,extension,runtime,gateway040 as g
from gateway040 import need

def dispatch(c,uid,live,x):
    who=g.owner(c,runtime.identity(uid),uid)
    op=x['op']
    if op in ('state','read'):return studio.api(c,uid,live,x)
    if op=='search':return extension.search(c,e.P,x['query'])
    if op=='audit':
        r=c.execute("select result from jobs where project=? and id=? and mode='line46' and identity_id=? and state='done'",(e.P,x['id'],who)).fetchone()
        need(r,'No completed job')
        data=json.loads(r[0])
        return {k:data.get(k) for k in ('status','checks','evidence','environment','metrics')}
    if op in ('draft','confirm','cancel'):
        key=x['request_id']
        need(re.fullmatch('[A-Za-z0-9_-]{8,64}',key),'Invalid request ID')
        if op=='draft':
            topic=x['topic'].strip()
            need(topic and not topic.startswith('@'),'Topic required')
            mode={'solo':'單席','quick':'快議','roundtable':'圓桌','debate':'辯論','blind':'盲評','team':'分工'}[x['mode']]
            names=x['agents']
            need(isinstance(names,list) and all(re.fullmatch('[a-zA-Z][a-zA-Z_0-9]*',n) for n in names),'Invalid agent')
            cmd=mode+' @'+','.join(names)+' '+topic
        else:
            need(re.fullmatch('[0-9a-f]{10}',x['code']),'Invalid confirmation code')
            cmd=('確認 ' if op=='confirm' else '取消 ')+x['code']
        r=e.handle(c,uid,'api2:'+key,cmd,live,'API',language=x.get('language','auto'),budget=x.get('memory_budget','standard'))
        if r is None:return {'duplicate':True}
        result={'duplicate':False,'text':r['text']}
        if op=='draft' and 'quickReply' in r:result['code']=r['quickReply']['items'][0]['action']['data'].split()[-1]
        if op=='confirm' and r['text'].startswith('已受理 '):result['id']=r['text'].split()[-1]
        return result
    raise ValueError('Unknown operation')
