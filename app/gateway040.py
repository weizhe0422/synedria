"""Offline contracts. Only trusted local adapters can call receive(). No network listeners."""
from dataclasses import dataclass
import hashlib, json, secrets, sqlite3, time
from contextlib import contextmanager

DDL={
'identities':"""id INTEGER PRIMARY KEY, channel TEXT NOT NULL, account TEXT NOT NULL,
 owner TEXT NOT NULL CHECK(owner='owner'), active INTEGER NOT NULL CHECK(active IN(0,1)),
 UNIQUE(channel,account)""",
'inbox':"""id INTEGER PRIMARY KEY, channel TEXT NOT NULL, eid TEXT NOT NULL,
 identity_id INTEGER NOT NULL REFERENCES identities, fingerprint TEXT NOT NULL,
 job TEXT NOT NULL REFERENCES jobs, UNIQUE(channel,eid)""",
'jobs':"""id TEXT PRIMARY KEY NOT NULL, project TEXT NOT NULL REFERENCES projects,
 identity_id INTEGER NOT NULL REFERENCES identities, topic TEXT NOT NULL, mode TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('queued','calling','unknown','done','cancelled')),
 budget INTEGER NOT NULL CHECK(budget BETWEEN 1 AND 12), result TEXT""",
'call_intent':"""id INTEGER PRIMARY KEY, job TEXT UNIQUE NOT NULL REFERENCES jobs,
 started INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('calling','unknown','done'))""",
'outbox':"""id INTEGER PRIMARY KEY, job TEXT UNIQUE NOT NULL REFERENCES jobs,
 identity_id INTEGER NOT NULL REFERENCES identities, message TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('pending','sent')), attempts INTEGER NOT NULL DEFAULT 0"""
}
def need(ok,msg):
    if not ok: raise ValueError(msg)

@contextmanager
def transaction(c):
    need(not c.in_transaction,'nested write')
    with c:
        c.execute('BEGIN IMMEDIATE')
        yield

def check(c):
    v=c.execute('pragma user_version').fetchone()[0]
    need(v in (5,6),'需要 Schema 5 或 6')
    if v==6:__import__('incidents').check(c)
    for table,cols in DDL.items():
        need(c.execute("select sql from sqlite_master where type='table' and name=?",(table,)).fetchone()==(f'CREATE TABLE {table}({cols})',),f'{table} 結構不符')
    need(c.execute("select sql from sqlite_master where name='single_call'").fetchone()==(INDEX,), '缺少執行限制')

INDEX="CREATE UNIQUE INDEX single_call ON jobs(state) WHERE state='calling'"
def migrate(k,c,sig,inject=None):
    with transaction(c):
        need(c.execute('pragma user_version').fetchone()==(4,) and k.verify(c)==sig,'來源變動或版本不符')
        for table,cols in DDL.items():
            c.execute(f'CREATE TABLE {table}({cols})')
        c.execute(INDEX)
        c.execute('pragma user_version=5')
        check(c)
        need(k.digest(c,4)==sig,'原七表變動')
        k.verify(c)
        if inject: inject()

def rollback(k,c,sig):
    with transaction(c):
        check(c)
        need(c.execute("pragma user_version").fetchone()==(5,), "Only Schema 5 may roll back")
        need(k.digest(c,4)==sig,'七表已有異動，停止回退')
        for table in DDL:
            need(not c.execute(f'select 1 from {table} limit 1').fetchone(),'閘道已有資料，停止回退')
        for table in ('inbox','outbox','call_intent','jobs','identities'):
            c.execute(f'drop table {table}')
        c.execute('pragma user_version=4')
        need(k.verify(c)==sig,'回退比對失敗')

def schema_command(k,c,action,path):
    version=c.execute('pragma user_version').fetchone()[0]
    if action=='upgrade5' and version==5:
        check(c); k.verify(c); print('Schema 5 已就緒'); return
    if action=='rollback4':
        check(c)
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as src:
            need(src.execute('pragma user_version').fetchone()==(4,),'須指定升級前 v4 備份')
        sig=k.inspect_copy(path)
        need(k.inspect_copy(k.backup(c))==k.export(c),'v5 備份不符')
        need(input('僅允許無新資料時回退，輸入 ROLLBACK4 > ')=='ROLLBACK4','取消')
        rollback(k,c,sig); print('ROLLBACK 4 PASS'); return
    need(version==4,'請使用已驗證的 Schema 4 資料庫')
    sig=k.verify(c)
    with k.contextlib.closing(sqlite3.connect(':memory:')) as tmp:
        c.backup(tmp)
        tmp.execute('pragma foreign_keys=ON')
        migrate(k,tmp,sig)
        rollback(k,tmp,sig)
    print('REHEARSE PASS · 記憶體副本 4 → 5 → 4，原七表一致')
    if action=='rehearse':return
    path=k.backup(c)
    need(k.inspect_copy(path)==sig,'備份還原失敗')
    print('請保留回退檔',path)
    need(input('停用舊程式，確認升級請輸入 UPGRADE5 > ')=='UPGRADE5','取消')
    migrate(k,c,sig)
    print('UPGRADE 5 PASS · v4 回退檔',path)

def identity(c,ch,uid,enable):
    need(ch in ('line','telegram','local') and uid and uid.strip()==uid,'身分格式錯誤')
    with transaction(c):
        c.execute("""insert into identities(channel,account,owner,active) values(?,?,'owner',?)
          on conflict(channel,account) do update set active=excluded.active""",(ch,uid,int(enable)))
        if not enable:
            c.execute("""update jobs set state='cancelled' where state='queued' and identity_id in
             (select id from identities where channel=? and account=?)""",(ch,uid))

@dataclass(frozen=True)
class Command:
    channel:str
    uid:str
    eid:str
    nonce:str
    topic:str
    mode:str='roundtable'
    project:str='AI-Lab'
    budget:int=9

def line_sim(e):
    need(e['source']['type']=='user','拒絕群組')
    return Command('line',e['source']['userId'],e['webhookEventId'],e['nonce'],e['message']['text'])

def telegram_sim(e):
    m=e['message']
    need(m['chat']['type']=='private' and m['chat']['id']==m['from']['id'],'拒絕群組')
    return Command('telegram',str(m['from']['id']),str(e['update_id']),e['nonce'],m['text'])

def owner(c,ch,uid):
    r=c.execute("select id from identities where channel=? and account=? and active=1 and owner='owner'",(ch,uid)).fetchone()
    need(r,'身分未綁定或已撤銷')
    return r[0]

def receive(c,x):
    # nonce is a shared, preconfirmed business request ID supplied by the local simulator.
    need(x.eid and x.nonce and 0<len(x.topic.strip())<=1200 and x.mode in ('debate','roundtable','team'),'無效指令')
    fp=hashlib.sha256(json.dumps(vars(x),sort_keys=True).encode()).hexdigest()
    with transaction(c):
        who=owner(c,x.channel,x.uid)
        row=c.execute('select fingerprint,job from inbox where channel=? and eid=?',(x.channel,x.eid)).fetchone()
        if row:
            need(row[0]==fp,'事件內容衝突')
            return row[1]
        data=(x.project,x.topic,x.mode,x.budget)
        old=c.execute('select project,topic,mode,budget from jobs where id=?',(x.nonce,)).fetchone()
        if old:need(old==data,'指令內容衝突')
        else:
            need(c.execute('select 1 from projects where name=?',(x.project,)).fetchone(),'未知專案')
            c.execute("insert into jobs(id,identity_id,project,topic,mode,budget,state) values(?,?,?,?,?,?,'queued')",
                      (x.nonce,who,*data))
        c.execute('insert into inbox(channel,eid,identity_id,fingerprint,job) values(?,?,?,?,?)',(x.channel,x.eid,who,fp,x.nonce))
    return x.nonce

def status(c,ch,uid,project,job):
    owner(c,ch,uid)
    row=c.execute('select state from jobs where project=? and id=?',(project,job)).fetchone()
    need(row,'無此專案任務')
    return row[0]

def claim(c):
    with transaction(c):
        if c.execute("select 1 from jobs where state='calling'").fetchone():return
        row=c.execute("""select j.id from jobs j join identities i on j.identity_id=i.id
          where i.active=1 and j.state='queued' and j.mode in ('roundtable','team','debate') order by j.rowid limit 1""").fetchone()
        if not row:return
        c.execute("update jobs set state='calling' where id=?",row)
        c.execute("insert into call_intent(job,started,state) values(?,?,'calling')",(row[0],int(time.time())))
        return row[0]

def recover(c):
    # Run only after the previous simulation worker has stopped.
    with transaction(c):
        for table in ('jobs','call_intent'):
            c.execute(f"update {table} set state='unknown' where state='calling'")

def finish(c,job,result):
    with transaction(c):
        need(c.execute("update jobs set state='done',result=? where id=? and state='calling'",(result,job)).rowcount==1,'狀態衝突')
        need(c.execute("update call_intent set state='done' where job=? and state='calling'",(job,)).rowcount==1,'缺少呼叫記錄')
        c.execute("""insert into outbox(job,identity_id,message,state)
           select id,identity_id,?,'pending' from jobs where id=?""",(result[:200],job))

def notify(c,send):
    row=c.execute("""select o.id,i.channel,i.account,o.job,o.message from outbox o join identities i
      on o.identity_id=i.id where o.state='pending' and i.active=1 order by o.id limit 1""").fetchone()
    if not row:return
    with transaction(c):c.execute('update outbox set attempts=attempts+1 where id=?',(row[0],))
    if send(*row[1:]):
        with transaction(c):c.execute("update outbox set state='sent' where id=?",(row[0],))

def demo():
    import kairos046 as k
    with k.contextlib.closing(sqlite3.connect(':memory:')) as c, k.tempfile.TemporaryDirectory() as temp:
        old=k.OUT
        try:
            k.OUT=k.Path(temp)
            c.execute('pragma foreign_keys=on')
            k.install_schema(c)
            migrate(k,c,k.export(c))
        finally:k.OUT=old
        identity(c,'line','U1',True); identity(c,'telegram','42',True)
        a=line_sim(dict(source=dict(type='user',userId='U1'),webhookEventId='E1',nonce='K42',message=dict(text='四席圓桌')))
        b=telegram_sim({'update_id':21,'nonce':'K42','message':{'chat':{'type':'private','id':42},'from':{'id':42},'text':a.topic}})
        for x in [a]*100+[b]:receive(c,x)
        need(c.execute('select count(*) from jobs').fetchone()==(1,),'重複')
        print('LINE × 100 + Telegram × 1 → 1 job',claim(c))
        print('Telegram 查詢',status(c,'telegram','42','AI-Lab','K42'))
        finish(c,'K42','模擬圓桌完成，未呼叫模型')
        notify(c,lambda *m:print('模擬通知',*m) or True)
        print('DEMO PASS')
