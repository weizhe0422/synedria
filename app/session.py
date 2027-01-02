"""Owner interventions at turn boundaries. jobs.result and memories stay in Schema 5."""
import datetime
import json
import re
import time

import gateway040 as g
import kairos046 as k
import runtime
from gateway040 import need


def load(c, project, owner, sid):
    row = c.execute("""select state,result,budget,topic from jobs
        where project=? and identity_id=? and mode='line46' and id=?""",
        (project, owner, sid)).fetchone()
    need(row, '找不到此任務')
    return row[0], json.loads(row[1]), row[2], row[3]


def panel(c, project, owner, sid):
    with c:
        c.execute('BEGIN')
        state, data, n, topic = load(c, project, owner, sid)
        live = data.get('live', {})
        cfg = data.get('cfg', {})
        rows = c.execute("""select who,body,created from lab_v1 join meetings using(sid)
                         where project=? and sid=? order by seq""", (project, sid)).fetchall()
        with mutex:
            partial = preview.get(sid, "") if state=="calling" else ""
        return dict(partial=partial,state=__import__('reliability').display_state(state,data), status=data['status'], topic=topic, total=n,
                    turns=rows[1:], live=live, blind=cfg.get('style')=='blind',
                    steps=[[s['who'], s['label']] for s in cfg.get('steps', [])],
                    environment=data.get('environment',cfg.get('runtime',{})))


def control(c, project, owner, x):
    with g.transaction(c):
        sid = x['id']
        state, data, n, _ = load(c, project, owner, sid)
        need(state in ('queued','calling'), '已結束或需人工復原')
        live = data.setdefault('live', {})
        need((x['action']=='pause' and x.get('guard')==live.get('guard',0)) or x['version'] == live.get('version',0), '進度已改變，請再次核對')
        cursor = live.get('cursor',0)
        need(cursor < n, '最後一席已開始')
        action = x['action']
        if action == 'note':
            text = x['text'].strip()
            need(data['cfg'].get('style')!='blind', '盲評禁止中途補充')
            need(0 < len(text) <= 1200 and text == k.clean(text), '請輸入 1–1200 字')
            notes = live.setdefault('notes', [])
            need(len(notes)<5, '每場最多五次補充')
            need(x.get('share') is True, '請確認分享給後續席位')
            notes.append(dict(start=cursor+1, text=text, time=int(time.time())))
        elif action in ('pause','resume'):
            need(bool(live.get('paused')) == (action=='resume'), '狀態已變更')
            live['paused'] = action=='pause'
            live['guard']=live.get('guard',0)+1
            if state=='queued':
                data['status']='已暫停' if live['paused'] else '等待續跑'
        else:
            raise ValueError('未知操作')
        live['version'] = live.get('version',0)+1
        c.execute('update jobs set result=? where id=?',(json.dumps(data),sid))
        return live['version']


def boundary(c, sid, i, status, data):
    # Read and advance under the same lock as control(). Never overwrite a new note.
    with g.transaction(c):
        latest = json.loads(c.execute("select result from jobs where id=? and state='calling'",(sid,)).fetchone()[0])
        live = latest.setdefault('live', {})
        paused = live.get('paused',False)
        if not paused:
            live['cursor'] = max(i+1,live.get('cursor',0))
        live['version'] = live.get('version',0)+1
        latest['status'] = '已暫停' if paused else status
        data.update(latest)
        c.execute('update jobs set state=?,result=? where id=?',
                  ('queued' if paused else 'calling', json.dumps(latest), sid))
        if paused:
            c.execute("update call_intent set state='done' where job=? and state='calling'",(sid,))
        return not paused


FIELDS = ['會議','決策','理由','異議與替代','前提','複查日','結果']


def decision(c, project, owner, x):
    with g.transaction(c):
        sid = x['id']
        need(load(c, project, owner, sid)[0]=='done', '限已完成的本專案會議')
        key = 'decision.'+sid
        need(re.fullmatch(r'decision\.[a-f0-9]{16}',key), '無效會議編號')
        need(k.bind(c,(project,'project',key)) == x['version'], '版本變動，請重新開啟')
        need(not c.execute("""select 1 from memories where project=? and scope='project'
            and fact_key=? and status='candidate'""",(project,key)).fetchone(), '已有待審決策')
        values = [sid]+[x[f].strip() for f in FIELDS[1:]]
        need(all(len(s.splitlines())<=1 and k.clean(s)==s for s in values), '各欄請用單行文字')
        need(values[1] and values[2], '請填寫決策與理由')
        if values[5]:
            need(datetime.date.fromisoformat(values[5]).isoformat()==values[5], '日期格式錯誤')
        body = '\n'.join(label+'：'+value for label,value in zip(FIELDS,values) if value)
        k.propose(c, project, 'project', key, body)
    return '已建立待審決策'


# The partial answer lives only in this process. Never write partial data into a run.
from contextvars import ContextVar
from contextlib import contextmanager
from threading import Lock

current = ContextVar('live_job', default=None)
preview = {}
mutex = Lock()


@contextmanager
def capture(sid):
    token = current.set(sid)
    try:
        yield
    finally:
        current.reset(token)
        with mutex:
            preview.pop(sid, None)


def stream(response):
    parts = []
    size = 0
    finished = False
    sid = current.get()
    while True:
        line = response.readline(65537)
        if not line:
            break
        size += len(line)
        need(len(line)<=65536 and size<=2097152,'串流內容過長')
        if not line.startswith(b'data:'):
            continue
        chunk = line[5:].strip()
        if chunk == b'[DONE]':
            break
        event = json.loads(chunk)
        need('error' not in event,'串流服務錯誤')
        __import__('observatory').provider_counts(event)
        if not event.get('choices'):
            continue
        choice = event['choices'][0]
        reason = choice.get('finish_reason')
        need(reason in (None,'stop'),'串流未完整結束')
        text = choice.get('delta',{}).get('content')
        if text:
            need(isinstance(text,str) and not finished, '串流內容異常')
            parts.append(text)
            if sid:
                with mutex:
                    preview[sid] = (preview.get(sid,'')+text)[-6000:]
        finished = finished or reason=='stop'
    value = ''.join(parts).strip()
    need(finished and value,'串流中斷，未自動重試')
    return value
