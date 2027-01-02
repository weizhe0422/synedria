"""Parallel council waves. Only the coordinator owns SQLite and trace updates."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
import time

import council
import observatory
from gateway040 import need


def capacity():
    limit = os.getenv('SYNEDRIA_PARALLEL', '4')
    need(limit in ('1','2','3','4'), 'SYNEDRIA_PARALLEL must be 1–4')
    return int(limit)


def wave(cfg, start):
    steps = cfg['steps']
    first = steps[start]
    indices = [start]
    if (cfg['mode'] != 'roundtable' or cfg.get('edition') != 43
            or first['label'] not in ('獨立提案', '交叉評論')):
        return indices
    backends = {council.backend(first['agent'])}
    width = min(cfg.get('parallel', 1), capacity())
    for i in range(start + 1, min(start + width, len(steps)-1)):
        s = steps[i]
        backend = council.backend(s['agent'])
        if (s['label'] != first['label'] or s['cut'] != first['cut']
                or s['cut'] > start or backend in backends):
            break
        indices.append(i)
        backends.add(backend)
    return indices


def _run(invoke):
    observatory.usage.set(None)
    observatory.charge.set(None)
    tick = time.monotonic()
    start = time.time_ns()//1_000_000
    try:body = invoke()
    except Exception as exc:
        return exc,int((time.monotonic()-tick)*1000),None,None,start
    need(isinstance(body, str) and body.strip(), 'Empty seat response')
    return body, int((time.monotonic()-tick)*1000), observatory.usage.get(), observatory.charge.get(), start


import reliability

def collect(db, cfg, seq, calls, retry):
    trace = cfg.setdefault('trace', {})
    tasks = {}
    for idx, (info, invoke) in calls.items():
        key = str(idx)
        step = cfg['steps'][idx]
        signature = hashlib.sha256(json.dumps([step,info],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        old = trace.get(key)
        if old:
            need(old['input'] == signature, '本輪輸入已改變')
            if old['state'] == 'saved':
                continue
            need(retry and old['state'] in ('calling','unknown'), '結果不明，未重送')
        trace[key] = dict(input=signature, who=step['who'], state='calling',
                          context=observatory.capture(info,cfg), started=int(time.time()),
                          previous=reliability.prior(old),attempts=(old or {}).get('attempts',0)+1)
        tasks[key] = invoke
    if not tasks:
        return
    council.checkpoint(db,cfg,seq)
    failures = []
    with ThreadPoolExecutor(max_workers=len(tasks),thread_name_prefix='seat') as pool:
        pending = {pool.submit(_run,fn):key for key,fn in tasks.items()}
        for future in as_completed(pending):
            row = trace[pending[future]]
            try:
                elapsed=0
                body, elapsed, usage, price, start = future.result()
                row['worker_start_ms'] = start
                if isinstance(body,Exception):raise body
            except Exception as exc:
                failures.append(exc)
                reliability.failed(row,exc,elapsed)
            else:
                row.update(state='saved',body=body,chars=len(body),elapsed_ms=elapsed)
                if price is not None:row['cost_usd']=price
                if usage:
                    row['usage'] = usage
            council.checkpoint(db,cfg,seq)
    if failures:
        raise failures[0]


def board(c, project, owner):
    """Allowlist operational metadata. No topics, credentials or responses."""
    jobs = []
    for num,sid,state,raw,spec in c.execute("""select j.rowid,j.id,j.state,j.result,r.spec
       from jobs j left join runs r on r.first_seq=(select min(seq) from lab_v1 where sid=j.id)
       where j.project=? and j.identity_id=? and j.mode='line46'
       and (j.state in ('queued','calling','unknown') or j.rowid=(
           select max(x.rowid) from jobs x where x.project=j.project and x.identity_id=j.identity_id
           and x.mode='line46' and x.state='done')) order by j.rowid""",(project,owner)):
        data = json.loads(raw)
        cfg = json.loads(spec) if spec else data.get('cfg',{})
        seats = []
        for i,s in enumerate(cfg.get('steps',[])):
            t = cfg.get('trace',{}).get(str(i),{})
            status = t.get('state','waiting')
            if status=='calling' and state=='unknown':
                status='unknown'
            seats.append(dict(name=s['who'],task=s['label'],state=status,
                              ms=t.get('elapsed_ms'),started=t.get('started'),attempts=t.get('attempts',0)))
        jobs.append(dict(num=f'K{num:03}',id=sid,state=reliability.display_state(state,data),paused=data.get('live',{}).get('paused',False),
                         width=cfg.get('parallel',1),seats=seats))
    last = next((j for j in jobs if j['state']=='done'),None)
    if last:
        jobs.remove(last)
    with observatory.store() as db:
        requests = [dict(id=r,author=a) for r,a in db.execute(
            "select id,author from requests where project=? and status='pending' order by rowid",(project,))]
    import followup
    return dict(now=int(time.time()),jobs=jobs,last=last,requests=requests,
                memories=[dict(id=i,key=k) for i,k in c.execute(
                    "select id,fact_key from memories where project=? and scope='project' and status='candidate' order by id",(project,))],
                reviews=[r for r in followup.queue(c,project,owner) if not r['acknowledged'] and r['state']!='tracked'])
