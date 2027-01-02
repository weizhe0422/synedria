"""Owner-only Studio inspections and single-step, revision-bound recovery."""
import hashlib
import json
import time
import runtime
from gateway040 import need, transaction

class Blocked(ValueError):
    """Local policy prevents resubmission. Never replay the original approval."""


def display_state(state, data):
    # Keep the Schema 5/6 SQL constraint and old restore gates intact.
    return 'blocked' if state=='unknown' and data.get('blocked') else state


def close_job(c, project, owner, request):
    """Owner acknowledges the possibility of external costs. No calls or deletes."""
    with transaction(c):
        sid=request['id']
        view=inspect(c,project,owner,sid)
        need(view['state'] in ('unknown','blocked','queued') and request.get('confirm') is True
             and view['revision']==request.get('revision'), '請重新核對任務進度並確認結案')
        raw=c.execute('select result from jobs where id=?',(sid,)).fetchone()[0]
        data=json.loads(raw)
        data['closure']=dict(previous=view['state'], reason=data['status'],
                             actor=owner, at=int(time.time()), revision=view['revision'])
        data['status']='已人工結案 · 未重送，舊呼叫仍可能計費'
        data.pop('resolution',None)
        need(c.execute("""update jobs set state='cancelled',result=? where id=? and project=?
                      and identity_id=? and state in ('unknown','queued')""",
                       (json.dumps(data,ensure_ascii=False),sid,project,owner)).rowcount==1,'任務已變動')
        c.execute("update call_intent set state='done' where job=?",(sid,))
        return data['closure']


class ModelError(ValueError):
    def __init__(self, message, category, code, inputs, outputs):
        super().__init__(message)
        self.diagnostic=dict(category=category,exit_code=code,input_chars=inputs,output_chars=outputs)

def failed(row, exc, elapsed):
    category=('timeout' if isinstance(exc,TimeoutError) else
              'missing-cli' if isinstance(exc,FileNotFoundError) else
              'access' if isinstance(exc,PermissionError) else
              'network' if isinstance(exc,ConnectionError) else 'unclassified')
    row.update(state='unknown',error=type(exc).__name__,elapsed_ms=elapsed,
               diagnostic=exc.diagnostic if isinstance(exc,ModelError) else dict(category=category))

def prior(old):
    if not old:return []
    return old.get('previous',[])+[{k:old[k] for k in
            ('attempts','started','elapsed_ms','diagnostic','error','delegate','state','usage','cost_usd') if k in old}]

def compatible(cfg):
    expected=cfg.get('runtime')
    now=runtime.service()
    return expected==now or (now['version']=='1.0.0-rc.1' and
        expected in [dict(now,version=v) for v in ('1.0.0-beta.4','1.0.0-beta.4.1','1.0.0-beta.5','1.0.0-beta.6','1.0.0-beta.7')] and cfg.get('edition')==43)

def inspect(c, project, owner, sid):
    job=c.execute("""select state,result,topic from jobs where project=? and identity_id=?
                   and mode='line46' and id=?""",(project,owner,sid)).fetchone()
    need(job,'找不到本人的任務')
    state,raw,topic=job
    data=json.loads(raw)
    state=display_state(state,data)
    run=c.execute('select spec from runs where first_seq=(select min(seq) from lab_v1 where sid=?)',(sid,)).fetchone()
    cfg=json.loads(run[0]) if run else data.get('cfg',{})
    trace=cfg.get('trace',{})
    seats=[]
    first=None
    for i,s in enumerate(cfg.get('steps',[])):
        t=trace.get(str(i),{})
        if first is None and t.get('state') not in ('recorded','saved'):
            first=i
        row={k:t[k] for k in ('attempts','state','elapsed_ms','started','diagnostic','error','chars',
                               'delegate','skipped','previous','usage','cost_usd') if k in t}
        ctx=t.get('context',{})
        row.update(name=s['who'],task=s['label'],memory=ctx.get('memory'),research=ctx.get('research'),
                   evidence=ctx.get('evidence'),messages=ctx.get('messages'))
        if t.get('state')=='saved':row['answer']=t['body']
        seats.append(row)
    choices=[]
    if (state=='unknown' and cfg.get('source')=='Studio' and compatible(cfg)
            and cfg.get('mode')=='roundtable' and not cfg.get('incident')
            and not runtime.room and not runtime.notify and first is not None
            and trace.get(str(first),{}).get('state') in ('unknown','calling')):
        choices=['retry']
        seat=seats[first]
        if seat['task']=='交叉評論':
            choices.append('skip')
            if cfg.get('style')=='standard':
                choices.extend('replace:'+n for n in cfg['roster'] if n!=seat['name'])
    revision=hashlib.sha256(json.dumps([state,raw,run],ensure_ascii=False).encode()).hexdigest()
    return dict(id=sid,state=state,topic=topic,seats=seats,index=first,choices=choices,
                revision=revision,closure=data.get('closure'),reason=data.get('status',''),sources=cfg.get('research',[]))

def enqueue(c,project,owner,x):
    with transaction(c):
        view=inspect(c,project,owner,x['id'])
        action=x.get('action')
        need(x.get('accept_cost') is True and x.get('revision')==view['revision']
             and action in view['choices'],'請重新核對狀態及費用')
        sid=x['id']
        data=json.loads(c.execute('select result from jobs where id=?',(sid,)).fetchone()[0])
        need(not data.get('live',{}).get('paused'),'請先核對暫停狀態')
        need(c.execute("select count(*) from jobs where mode='line46' and state in ('queued','calling')").fetchone()[0]<3,'佇列已滿')
        decision=dict(index=view['index'],action=action,at=time.time(),owner=owner)
        data.setdefault('decisions',[]).append(decision)
        data.update(resolution=decision,confirmed=time.time(),status='等待人工復原')
        need(c.execute("update jobs set result=?,state='queued' where id=? and state='unknown'",
                       (json.dumps(data),sid)).rowcount==1,'狀態已更新')
    return dict(queued=True)

def phase(info,cfg,i):
    if cfg.get('mode')!='roundtable' or cfg.get('runtime',{}).get('version')=='1.0.0-beta.4':return
    if i<len(cfg['roster']):
        info['phase']='Independent proposal. Evaluate hypotheses now. Research snippets, if selected, are withheld until review or synthesis. Do not stop for missing snippets.'
    elif i==len(cfg['steps'])-1:
        info['phase']='Synthesis. Disclose skipped or delegated reviews and remaining uncertainties.'
    else:info['phase']='Peer review. Check proposals against only the evidence actually provided.'
