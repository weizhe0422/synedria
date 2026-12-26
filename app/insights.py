"""Owner-scoped human evidence decisions, report views and local reliability signals."""
import hashlib
import json
import sqlite3
import time
from datetime import datetime, timezone

import kairos046 as k
import observatory
import research
import session
from gateway040 import need, transaction


def restore_notice():
    marker = k.DB / 'restore-notice.json'
    return json.loads(marker.read_text()) if marker.exists() else None


def integrity(c):
    k.check_revision_table(c)
    sql = c.execute("select sql from sqlite_master where type='index' and name='active_fact'").fetchone()
    expected = "createuniqueindexactive_factonmemories(project,scope,fact_key)wherestatus='approved'"
    need(sql and ''.join(sql[0].lower().split()) == expected, '有效記憶唯一索引缺失或已改變')
    need(not c.execute("""select 1 from memories where status='approved'
         group by project,scope,fact_key having count(*)>1 limit 1""").fetchone(), '重複核准')
    need(not c.execute("""select 1 from memories m where m.supersedes is not null
        and not exists(select 1 from memories base where base.id=m.supersedes
        and base.project=m.project and base.scope=m.scope and base.fact_key=m.fact_key) limit 1""").fetchone(),
        '版本鏈跨越資料範圍')


def safety(c):
    try:
        integrity(c)
        return dict(ok=True,notice=restore_notice())
    except (sqlite3.DatabaseError,OSError,json.JSONDecodeError):
        return dict(ok=False,error='無法驗證記憶或還原紀錄',notice=None)
    except ValueError as exc:
        return dict(ok=False,error=str(exc),notice=None)


def health(c, project, owner):
    rows = c.execute("""select spec from jobs j join runs r on r.first_seq=
        (select min(seq) from lab_v1 where sid=j.id)
        where j.identity_id=? and j.project=? and j.mode='line46' order by j.rowid desc limit 30""",
        (owner,project))
    seats = {}
    for raw, in rows:
        cfg = json.loads(raw)
        if cfg.get('runtime',{}).get('mode')!='live':
            continue
        for t in cfg.get('trace',{}).values():
            for v in [*t.get('previous',[]),t]:
                name = v.get('delegate') or t['who']
                item = seats.setdefault(name,dict(calls=0,failures=0,last=0,wait=0))
                if v.get('state')=='calling' or (v is t and t.get('skipped')):
                    continue
                item['calls']+=1
                failed = v.get('state')=='unknown'
                item['failures']+=int(failed)
                at = v.get('started',0)
                if at>=item['last']:
                    kind = v.get('diagnostic',{}).get('category','unknown') if failed else 'ok'
                    wait = max(0,int(at+900-time.time())) if kind in ('quota','rate-limit','auth') else 0
                    item.update(last=at,signal=kind,wait=wait)
    return seats


def packet(c, project, owner, sid):
    state,data,_,topic=session.load(c,project,owner,sid)
    need(state=='done','僅接受已完成的會議')
    cfg,h=k.current(c,sid)
    refs=cfg.get('research',[])
    by_name={}
    turns=[]
    for i,(_,name,body,_) in enumerate(h[1:]):
        t=cfg.get('trace',{}).get(str(i),{})
        label=cfg['steps'][i]['label']
        turn=dict(step=i+1,name=name,label=label,text=body,skipped=bool(t.get('skipped')),
                  delegate=t.get('delegate'),citations=research.verify(body,refs))
        turns.append(turn)
        if label in ('獨立提案','交叉評論'):
            by_name.setdefault(name,[]).append(turn)
    return dict(topic=topic,status=data['status'],turns=turns,groups=list(by_name.values()),
                sources=refs,entries=data.get('ledger',[]),decisions=data.get('decisions',[]))


def record(c, project, owner, x):
    sid=x['id']
    with transaction(c):
        state,data,_,_=session.load(c,project,owner,sid)
        need(state=='done','會議尚未完成')
        entries=data.setdefault('ledger',[])
        need(len(entries)==x.get('revision') and len(entries)<200,'紀錄已更新或已滿')
        cfg,h=k.current(c,sid)
        def field(key,limit):
            value=x.get(key,'').strip()
            need(0<len(value)<=limit and k.clean(value)==value and not observatory.secret.search(value),'欄位長度或敏感資訊不符')
            return value
        item=dict(kind=x['kind'],at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                  note=field('note',600),author=owner,number=len(entries)+1)
        if item['kind']=='claim':
            ref=next((r for r in cfg.get('research',[]) if r['id']==x['source']),None)
            quote=field('quote',1200)
            verdict=x['verdict']
            need(ref and verdict in ('支持','矛盾','不足','待查'),'請核對來源及判讀')
            need(len(quote)>=8 and quote in ref['excerpt'] and hashlib.sha256(ref['excerpt'].encode()).hexdigest()==ref['sha256'],'摘錄與來源不符')
            item.update(source=ref['id'],sha256=ref['sha256'],quote=quote,claim=field('claim',400),verdict=verdict)
        elif item['kind']=='change':
            s=x['step']
            need(type(s)==int and 1<=s<len(h) and cfg['steps'][s-1]['label']=='交叉評論'
                 and not cfg['trace'][str(s-1)].get('skipped'),'此席無互評')
            item.update(step=s,name=h[s][1])
        else:
            need(item['kind']=='outcome' and x['verdict'] in ('符合','部分符合','推翻','無法判定'),'請核對結果')
            need(c.execute("""select 1 from memories where project=? and scope='project' and fact_key=?
                  and id=? and status='approved' and (valid_until is null or valid_until>date('now'))""",
                  (project,'decision.'+sid,x['memory'])).fetchone(),'請先核准或重新核對現行決策')
            item.update(memory=x['memory'],verdict=x['verdict'])
        entries.append(item)
        c.execute("update jobs set result=? where id=? and identity_id=? and project=?",
                  (json.dumps(data,ensure_ascii=False),sid,owner,project))
    return item
