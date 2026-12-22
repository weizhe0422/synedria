"""Append-only incident journal. No implicit use as project memory."""
from datetime import datetime, timezone
import json, secrets, hashlib, re
from gateway040 import need, transaction

DDL = {
    'incident_log': """CREATE TABLE incident_log(seq INTEGER PRIMARY KEY AUTOINCREMENT,
project TEXT NOT NULL REFERENCES projects(name), owner INTEGER NOT NULL REFERENCES identities(id),
cid TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>0), kind TEXT NOT NULL,
recorded TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(project,owner,cid,revision))""",
    **{'incident_no_'+op: f"CREATE TRIGGER incident_no_{op} BEFORE {op} ON incident_log BEGIN SELECT RAISE(ABORT,'sealed'); END"
       for op in ('update','delete')}
}

def check(c):
    for name,sql in DDL.items():
        need(c.execute('select sql from sqlite_master where name=?',(name,)).fetchone()==(sql,), 'Incident schema mismatch')

def migrate(c,signature):
    import kairos046 as k
    with transaction(c):
        need(c.execute('pragma user_version').fetchone()==(5,) and k.verify(c)==signature,'Schema or source changed')
        need(not c.execute("select 1 from jobs where state in ('calling','queued','unknown')").fetchone(),'Finish or cancel outstanding jobs')
        for sql in DDL.values():c.execute(sql)
        c.execute('pragma user_version=6')
        need(k.digest(c,5)==signature,'Source changed')
        k.verify(c)

def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')

def timestamp(value,default):
    if not value:return default
    t=datetime.fromisoformat(value)
    need(t.tzinfo is not None,'時間必須附時區，如 +08:00')
    return t.astimezone(timezone.utc).isoformat(timespec='microseconds')

def records(c,p,o,cid):
    rows=c.execute('select revision,kind,recorded,payload from incident_log where project=? and owner=? and cid=? order by revision',(p,o,cid))
    return [dict(rev=r,kind=k,time=t,**json.loads(x)) for r,k,t,x in rows]

def write(c,p,o,cid,rev,kind,payload):
    c.execute('insert into incident_log(project,owner,cid,revision,kind,recorded,payload) values(?,?,?,?,?,?,?)',
              (p,o,cid,rev,kind,now(),json.dumps(payload,ensure_ascii=False)))

def content(x,key,n=8000):
    v=x.get(key)
    need(isinstance(v,str) and 0<len(v.strip())<=n and '\x00' not in v,'請檢查 '+key+' 長度與內容')
    return v.strip()

def replay(rows,cutoff):
    # No operator backdating. Both first knowledge and actual capture gate access.
    limit=timestamp(cutoff,None)
    need(limit and limit<=now(),'請指定過去的時間點及時區')
    eligible=[r for r in rows if r['kind']=='evidence' and r['time']<=limit and r['known']<=limit]
    need(eligible,'該時間點尚無已收錄證據')
    text='\n\n'.join(f"[Evidence #{r['rev']}]\n{r['text']}" for r in eligible)
    need(len(text)<=8000,'證據超過 8,000 字，請選擇較早時間或以單筆證據開會')
    return dict(text=text,cutoff=limit,refs=[r['rev'] for r in eligible])

def api(c,p,o,x):
    need(c.execute('pragma user_version').fetchone()==(6,),'請停服後執行 ./synedria upgrade-cases')
    kind=x['kind']
    if kind=='list':
        return [dict(id=i,title=json.loads(t)["title"],rev=r) for i,t,r in c.execute("""select cid,max(case when revision=1 then payload end),max(revision)
            from incident_log where project=? and owner=? group by cid order by max(seq) desc""",(p,o))]
    if kind=='read':return records(c,p,o,x['id'])
    if kind=='replay':
        rows=records(c,p,o,x['id'])
        need(rows and rows[-1]['rev']==x['rev'],'案件已更新')
        return replay(rows,x.get('cutoff'))
    with transaction(c):
        cid=secrets.token_hex(8) if kind=='new' else x['id']
        rows=records(c,p,o,cid)
        if kind=='new':
            text=content(x,'text')
            write(c,p,o,cid,1,'case',dict(title=text.splitlines()[0][:64]))
            kind='evidence'
            rev=2
        else:
            need(rows and rows[-1]['rev']==x.get('rev'),'案件已變更或不可讀，請重新開啟')
            rev=len(rows)+1
        if kind=='evidence':
            t=now()
            known=timestamp(x.get('known'),t)
            occurred=timestamp(x.get('occurred'),None)
            need(known<=t and (not occurred or occurred<=known),'事件時間、得知時間或時區錯誤')
            text=content(x,'text').replace('\r\n','\n').replace('\r','\n')
            data=dict(text=text,known=known,occurred=occurred,sha256=hashlib.sha256(text.encode()).hexdigest())
            if x.get('filename'):
                name=content(x,'filename',180)
                need(name.isprintable() and '/' not in name and chr(92) not in name and
                     re.search(r'(?i)\.(txt|log|sql|plan|csv|md|json)$',name),'僅支援純文字附件')
                data['filename']=name
        elif kind=='hypothesis':
            data=dict(text=content(x,'text'),test=content(x,'test'))
        elif kind=='decision':
            need(x.get('confirm') is True,'須明確確認鎖定')
            previous=next((r for r in reversed(rows) if r['kind']=='decision'),None)
            keep={(i['kind'],i['text']):i for i in (previous or {}).get('items',[])}
            items=[]
            seen=set()
            for field in ('assumption','prediction','dissent','refutation'):
                for line in x.get(field,'').splitlines():
                    line=line.strip()
                    if not line:continue
                    pair=(field,line)
                    need(pair not in seen,'同類條目不可重複')
                    seen.add(pair)
                    items.append(keep.get(pair) or dict(id=f'D{rev}.{len(items)+1}',kind=field,text=line))
            need(len(items)<=60 and sum(len(i['text']) for i in items)<=8000,'決策條目太多')
            data=dict(text=content(x,'text'),items=items,supersedes=previous['rev'] if previous else None,
                      retired=[i['id'] for pair,i in keep.items() if pair not in seen])
        elif kind=='outcome':
            target=x.get('target','')
            valid={i['id'] for r in rows for i in r.get('items',[])}|{'H'+str(r['rev']) for r in rows if r['kind']=='hypothesis'}
            need(target=='' or target in valid,'無效的回填對象')
            need(x.get('verdict') in ('成立','排除','無法判定'),'無效判定')
            need(any(r['kind']=='evidence' and r['rev']==x.get('evidence') for r in rows),'請指定本案證據')
            version=next((r['rev'] for r in reversed(rows) if any(i['id']==target for i in r.get('items',[]))),None)
            data=dict(target=target,decision_revision=version,verdict=x['verdict'],evidence=x['evidence'],text=content(x,'text'),lesson=str(x.get('lesson','')).strip())
        elif kind=='reuse':
            need(x.get('answer') in ('有','沒有','不確定'),'請選擇回饋')
            data=dict(text=x['answer'])
        else:raise ValueError('Unknown case event')
        write(c,p,o,cid,rev,kind,data)
        return dict(id=cid,rev=rev)

def prepare(c,p,o,x,cfg,topic):
    import runtime
    need(runtime.mode=='demo' or (runtime.local_only and not runtime.notify and not runtime.room),'事故議會限示範或地端專用模式')
    need(cfg['style']=='blind','事故議會使用盲評')
    check(c)
    rows=records(c,p,o,x['id'])
    need(rows and rows[-1]['rev']==x['rev'],'案件已更新')
    if 'cutoff' in x:
        snap=replay(rows,x['cutoff'])
        need(topic==snap['text'] and cfg['memory_budget']=='none','重演只允許當時的原始證據，禁用歷史記憶')
        cfg['incident']=dict(id=x['id'],rev=x['rev'],evidence=snap['refs'],cutoff=snap['cutoff'])
    else:
        source=next((r for r in rows if r['kind']=='evidence' and r['rev']==x['evidence']),None)
        need(source and topic==source['text'],'每場限選一份原始證據，請勿更動')
        cfg['incident']=dict(id=x['id'],rev=x['rev'],evidence=x['evidence'])
    cfg['incident']['digest']=hashlib.sha256(topic.encode()).hexdigest()
    n=len(cfg['roster'])
    offset=secrets.randbelow(3)
    for i,step in enumerate(cfg['steps']):
        if i<n:
            step['task']='僅依本次證據提出可推翻的假設、最小採證與風險。可列多因或無法判定。禁止署名、猜測作者或捏造觀測。'
            step['neutral']=True
        elif i<2*n:
            step['task']+=' 本輪角度：'+('查核證據','提出反例','設計驗證')[(i+offset)%3]

def link(c,p,o,cfg,sid):
    x=cfg['incident']
    rows=records(c,p,o,x['id'])
    need(rows and rows[-1]['rev']==x['rev'],'案件已變更，請重新預覽')
    write(c,p,o,x['id'],len(rows)+1,'meeting',dict(text=sid,evidence=x['evidence'],cutoff=x.get('cutoff'),digest=x['digest']))
