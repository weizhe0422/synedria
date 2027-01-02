"""Release qualification on a disposable synthetic workspace, or local health sampling."""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from gateway040 import need

HERE = Path(__file__).resolve().parent
QUESTION = ('A synthetic Oracle query took 3 seconds, then 900. No plans or statistics are available. '
            'Give competing hypotheses and a minimal read-only diagnostic. Do not invent evidence.')
SEATS = ['Claude', 'Codex', 'Gemini', 'Grok']


def acceptance(live):
    import runtime
    if live:
        need(not runtime.local_only, 'Local-only mode cannot run the four external CLIs')
        print(QUESTION)
        print('Temporary workspace. The four configured CLI accounts receive this public problem, '
              'seat descriptions, process instructions and discussion. No project memory or research. '
              'Four proposals, four reviews and one Claude synthesis. Up to nine paid calls. '
              'An incomplete response may still be billed. Results are discarded after this check.')
        need(sys.stdin.isatty() and input('Type LIVE to proceed > ')=='LIVE','Cancelled')
    with tempfile.TemporaryDirectory(prefix='synedria-check-') as scratch:
        home=str(Path(scratch)/'check')
        env=dict(os.environ,SYNEDRIA_HOME=home,KAIROS_HOME=home,SYNEDRIA_PARALLEL='4',
                 SYNEDRIA_RESEARCH='0',SYNEDRIA_STREAM='0')
        cmd=[sys.executable,'-B',str(HERE/'acceptance.py'),'live' if live else 'demo']
        child=subprocess.run(cmd,env=env,cwd=scratch,stdin=subprocess.DEVNULL)
        need(child.returncode==0,'Acceptance incomplete. No retries. Check CLI access and billing before another run.')


def _worker():
    import engine as e
    import kairos046 as k
    import main
    import observatory
    import public_api
    import runtime
    import studio
    import vault
    mode=sys.argv[1]
    need(mode in ('demo','live') and k.ROOT==Path.cwd()/'check' and not k.ROOT.exists(),'Temporary workspace required')
    need(mode!='live' or not runtime.local_only,'Local-only mode')
    runtime.mode=mode
    runtime.notify=runtime.room=False
    e.P='Acceptance'
    uid='local-owner'
    e.local_uid=uid
    with open(os.devnull,'w') as null,contextlib.redirect_stdout(null):
        main.fresh(e.P)
        with e.db() as c:
            def api(**req):return public_api.dispatch(c,uid,True,req)
            d=api(op='draft',mode='roundtable',agents=SEATS,topic=QUESTION,
                  language='en',memory_budget='none',request_id='check-draft')
            job=api(op='confirm',code=d['code'],request_id='check-confirm')['id']
            need(e.claim(c,uid)==job,'Queue mismatch')
            start=time.monotonic()
            done=e.execute(c,uid,job)
            elapsed=round(time.monotonic()-start,3)
            view=studio.api(c,uid,True,dict(op='inspect_job',id=job))
            if not done:
                print(json.dumps([dict(seat=s['name'],state=s.get('state'),reason=s.get('diagnostic',{}).get('category'))
                                  for s in view['seats'] if s.get('state')=='unknown']),file=sys.stderr)
                raise ValueError('Incomplete meeting')
            cfg,_=k.current(c,job)
            trace=cfg['trace']
            audit=api(op='audit',id=job)
            need(cfg['parallel']==4 and cfg['roster']==SEATS and len(trace)==9 and
                 all(t['attempts']==1 and t['state']=='recorded' for t in trace.values())
                 and audit['checks'] and all(audit['checks'].values()),'Incomplete audit')
            waves=[]
            for offset in (0,4):
                rows=[trace[str(i)] for i in range(offset,offset+4)]
                ms=min(t['worker_start_ms']+t['elapsed_ms'] for t in rows)-max(t['worker_start_ms'] for t in rows)
                waves.append(dict(common_overlap_ms=max(0,ms),seat_ms=[t['elapsed_ms'] for t in rows]))
            need(mode=='demo' or all(w['common_overlap_ms']>0 for w in waves),'Four-way overlap unconfirmed')
        snapshot=vault.snapshot()
        verified=vault.rehearse(snapshot,e.P)
    print(json.dumps(dict(version=runtime.service()['version'],mode=mode,steps=len(trace),seats=SEATS,
                          wall_seconds=elapsed,waves=waves,metering=observatory.metering(trace),
                          restore=verified['status'],model_calls=9 if mode=='live' else 0)))


def soak(hours,port):
    need(0<hours<=168,'Choose 1–168 hours')
    start=last=time.time()
    goal=start+hours*3600
    failures=samples=0
    while True:
        now=time.time()
        gap=now-last
        last=now
        try:
            result=subprocess.run([sys.executable,'-B',str(HERE/'main.py'),'health','--port',str(port)],
                                  capture_output=True,text=True,timeout=45)
            health=json.loads(result.stdout.splitlines()[-1])
            ok=result.returncode==0 and 0<=gap<=360 and (health['snapshot_age_seconds'] or 0)>=0
        except (OSError,ValueError,IndexError,subprocess.TimeoutExpired):
            ok=False
            health={}
        failures+=int(not ok)
        samples+=1
        print(json.dumps(dict(at=int(now),healthy=ok,gap_seconds=round(gap),sample=samples,
                              failures=failures,health=health)),flush=True)
        if now>=goal:break
        time.sleep(max(0,min(300,goal-time.time())))
    need(failures==0 and samples>=hours*12,'Health checks or sampling coverage failed')
    print(f'HEALTH SAMPLING PASS · {hours}h · {samples} samples')


if __name__=='__main__':
    try:_worker()
    except Exception as exc:
        print('Check failed:',type(exc).__name__,file=sys.stderr)
        sys.exit(1)
