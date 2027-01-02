"""Project-scoped Studio access, call controls and derived metrics."""
import contextlib, contextvars, hashlib, json, math, re, secrets, sqlite3, time
import runtime
from gateway040 import need

usage=contextvars.ContextVar('usage',default=None)
charge=contextvars.ContextVar('charge',default=None)


def provider_counts(obj,claude=False):
    fields=('input_tokens','output_tokens') if claude else ('prompt_tokens','completion_tokens')
    counts=obj.get('usage')
    if isinstance(counts,dict) and all(type(counts.get(key))==int and 0<=counts[key]<=10**10 for key in fields):
        usage.set([counts[key] for key in fields])
    price=obj.get('total_cost_usd')
    if type(price) in (int,float) and 0<=price<=10**8 and math.isfinite(price):
        charge.set(price)


def metering(trace):
    calls=[]
    for row in trace.values():
        calls.extend(row.get('previous',[]))
        if not row.get('skipped'):calls.append(row)
        # Some pre-Beta 5 traces contain only the last attempt.
        calls.extend({} for _ in range(min(1000,row.get('attempts',1)-len(row.get('previous',[]))-1)))
    tokens=[sum(t['usage']) for t in calls if t.get('usage')]
    prices=[t['cost_usd'] for t in calls if t.get('cost_usd') is not None]
    return dict(calls=len(calls),tokens=sum(tokens) if tokens else None,token_reports=len(tokens),
                usd=sum(prices) if prices else None,cost_reports=len(prices))

secret=re.compile(r'(?i)(?:\b(?:password|access_token|api[_-]?key|client_secret)\s*[:=]\s*\S+|authorization:\s*bearer\s+\S+|-----BEGIN [A-Z ]*PRIVATE KEY-----|://[^/\s:@]+:[^/\s@]+@)')

@contextlib.contextmanager
def store():
    runtime.private.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=runtime.private/'control.sqlite'
    need(not path.is_symlink(),'Invalid control store')
    path.touch(mode=0o600,exist_ok=True)
    with contextlib.closing(sqlite3.connect(path)) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS members(project,name,role,digest UNIQUE,PRIMARY KEY(project,name));
        CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,project,author,topic,status,created);
        CREATE TABLE IF NOT EXISTS events(project,ts,actor,action,ref);
        CREATE TABLE IF NOT EXISTS rules(project PRIMARY KEY,version,cap,price_in,price_out);
        """)
        yield db

def log(db,p,user,action,ref=''):
    db.execute('insert into events values(?,?,?,?,?)',(p,int(time.time()),user,action,ref))

def member(p,name,role):
    need(re.fullmatch('[A-Za-z][A-Za-z0-9_-]{1,31}',name) and name.lower()!='owner','Invalid username')
    need(role in ('observer','proposer','revoke'),'Unknown role')
    token=secrets.token_urlsafe(36)
    with store() as db:
        db.execute("delete from members where project=? and name=?",(p,name))
        db.execute("update requests set status='withdrawn' where project=? and author=? and status='pending'",(p,name))
        if role!='revoke':
            db.execute('insert into members values(?,?,?,?)',(p,name,role,hashlib.sha256(token.encode()).hexdigest()))
        log(db,p,'owner',role,name)
    return token if role!='revoke' else 'Revoked'

def authenticate(p,value):
    if not value.startswith('Bearer ') or len(value)!=55:return None
    with store() as db:
        return db.execute('select name,role from members where project=? and digest=?',(p,hashlib.sha256(value[7:].encode()).hexdigest())).fetchone()

def policy(p):
    if not (runtime.private/'control.sqlite').exists():return (0,12,0,0)
    with store() as db:
        return db.execute('select version,cap,price_in,price_out from rules where project=?',(p,)).fetchone() or (0,12,0,0)

def guard(p,cfg,content,preview=False):
    version,cap,_,_=policy(p)
    reason=None
    if len(cfg['steps'])>cap:reason='超過工作區呼叫上限'
    elif cfg.get('policy_revision',0)!=version and not preview:reason='政策已更新，請重新預覽'
    elif secret.search(content):reason='疑似憑證，請先遮罩'
    if reason:
        with store() as db:log(db,p,'system','blocked',reason)
        raise ValueError(reason)
    if preview:cfg['policy_revision']=version

def control(p,user,role,x):
    op=x['op']
    with store() as db:
        db.execute('begin immediate')
        if op=='submit' and role=='proposer':
            topic=x['topic'].strip()
            need(0<len(topic)<=8000 and not secret.search(topic),'請檢查長度或移除憑證')
            need(db.execute("select count(*) from requests where project=? and author=? and status='pending'",(p,user)).fetchone()[0]<10,'最多十筆待審')
            key=secrets.token_hex(8)
            db.execute("insert into requests values(?,?,?,?,'pending',?)",(key,p,user,topic,int(time.time())))
            log(db,p,user,'submit',key)
            return key
        need(role=='owner','權限不足')
        if op=='rule':
            cap,a,b=x['cap'],x['a'],x['b']
            need(type(cap)==int and 1<=cap<=12 and all(type(v) in (float,int) and 0<=v<=10000 for v in (a,b)),'請檢查呼叫上限與單價')
            rev=db.execute('select version from rules where project=?',(p,)).fetchone() or (0,)
            need(rev[0]==x['revision'],'設定已變更')
            db.execute('insert or replace into rules values(?,?,?,?,?)',(p,rev[0]+1,cap,a,b))
            log(db,p,user,'policy',str(rev[0]+1))
            return True
        need(op=='resolve' and x['status'] in ('approved','rejected'),'Invalid action')
        need(db.execute("update requests set status=? where project=? and id=? and status='pending' and topic=?",(x['status'],p,x['id'],x['topic'])).rowcount==1,'提案已變更')
        log(db,p,user,x['status'],x['id'])
        return True

def route(p,topic):
    import teams
    need(0<len(topic.strip())<=8000 and not secret.search(topic),'請檢查議題')
    cap=policy(p)[1]
    if re.search('事故|故障|incident|outage|慢查詢',topic,re.I):
        return dict(reason='建議從事故案件選取證據，採用地端盲評。')
    if re.search('刪除|上線|deploy|drop |正式環境',topic,re.I):
        return dict(reason='高風險操作，請擁有者先審查。議會僅提供文字分析。')
    import roster
    available=[x for x in roster.read().values() if x['enabled'] and x['line']]
    if len(available)==1:
        return dict(mode='單席',names=[available[0]['name']],reason='一位可選成員')
    rows=teams.suggest(topic,max(3,min(5,cap)))
    if re.search('解釋|摘要|翻譯|explain|summarize',topic,re.I) or cap<3:
        return dict(mode='單席',names=[rows[0]['name']],reason='單次回答 · 1 次')
    if cap>=4 and len(rows)>=4 and re.search('取捨|架構|遷移|migrat|trade.off',topic,re.I):
        return dict(mode='辯論',names=[r['name'] for r in rows],reason='正反查裁 · 4 次')
    return dict(mode='快議',names=[r['name'] for r in rows],reason=f'依專業匹配組隊 · {len(rows)+1} 次')

def capture(info,cfg):
    return dict(memory=['M'+str(m['id']) for m in info.get('memory',[]) if isinstance(m,dict) and 'id' in m],
                evidence=cfg.get('incident',{}).get('evidence',[]),parent=cfg.get('parent_sid'),
                research=[r['id'] for r in info.get('research',[])],messages=len(info.get('discussion',[])),topic_chars=len(info.get('topic','')))

def analytics(c,p,o):
    if c.execute('pragma user_version').fetchone()[0]!=6:return {}
    import incidents
    stats={}
    for cid, in c.execute('select distinct cid from incident_log where project=? and owner=?',(p,o)):
        rows=incidents.records(c,p,o,cid)
        latest={r['target']:r['verdict'] for r in rows if r['kind']=='outcome'}
        active=next((r['items'] for r in reversed(rows) if r['kind']=='decision'),[])
        for item in active+[dict(kind='hypothesis',id='H'+str(r['rev'])) for r in rows if r['kind']=='hypothesis']:
            group=stats.setdefault(item['kind'],dict.fromkeys(['成立','排除','無法判定','待驗證'],0))
            group[latest.get(item['id'],'待驗證')]+=1
    return stats

def report(c,p,o,user,role,scope='all'):
    need(scope in ('all','demo','live'),'Invalid filter')
    rules=policy(p)
    jobs=[]
    times=[]
    totals={}
    for sid,state,spec in c.execute("""select j.id,j.state,r.spec from jobs j
         left join lab_v1 l on l.seq=(select min(seq) from lab_v1 where sid=j.id)
         left join runs r on r.first_seq=l.seq where j.project=? and j.identity_id=? and j.mode='line46'
         order by j.rowid desc limit 80""",(p,o)):
        cfg=json.loads(spec or '{}')
        if scope!='all' and cfg.get('runtime',{}).get('mode')!=scope:continue
        steps=[]
        for i,s in enumerate(cfg.get('steps',[])):
            t=cfg.get('trace',{}).get(str(i),{})
            ms=t.get('elapsed_ms')
            if ms is not None:times.append(ms)
            row={k:t.get(k) for k in ('elapsed_ms','attempts','chars','usage','context','started','error')}
            steps.append(dict(row,name=s['who'],label=s['label'],state=t.get('state','waiting')))
            if t:
                m=totals.setdefault(s['who'],dict(attempts=0,ms=[],tokens=0,priced=0,usd=0))
                m['attempts']+=t['attempts']
                if ms is not None:m['ms'].append(ms)
                if t.get('usage'):
                    a,b=t['usage']
                    m['tokens']+=a+b
                    if rules[2] and rules[3]:
                        m['usd']+=(a*rules[2]+b*rules[3])/1e6
                        m['priced']+=1
        jobs.append(dict(id=sid,state=state,steps=steps,mode=cfg.get('runtime',{}).get('mode','—')))
    times.sort()
    with store() as db:
        query='select id,author,topic,status from requests where project=?'
        args=(p,)
        if role!='owner':
            query+=' and author=?'
            args+=(user,)
        requests=list(db.execute(query+" order by status='pending' desc,rowid desc limit 100",args))
        events=list(db.execute('select ts,actor,action,ref from events where project=? order by rowid desc limit 20',(p,))) if role=='owner' else []
    return dict(role=role,user=user,rules=rules,local=runtime.local_only,jobs=jobs if role=='owner' else [],
                stats=analytics(c,p,o),totals=totals,requests=requests,events=events,n=len(times),
                pct=[times[math.ceil(q*len(times))-1] for q in (.5,.95,.99)] if times else [])
