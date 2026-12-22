"""Kairos LINE roundtable pilot. Default preview. --live permits one confirmed meeting."""
import base64, contextlib, getpass, hashlib, hmac, http.client, json, queue, re, sqlite3, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

DB=Path.home()/'.kairos-test-fixtures/kairos.db'
MAX=262144

def status(path):
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=2)) as c:
        c.execute('PRAGMA trusted_schema=OFF')
        c.execute('PRAGMA query_only=ON')
        c.execute('BEGIN')
        if c.execute('PRAGMA user_version').fetchone()!=(5,):raise ValueError('需要 Schema 5')
        n,m=c.execute("""select count(distinct sid),count(*) from meetings join lab_v1 using(sid)
                         where project='AI-Lab'""").fetchone()
        a=c.execute("""select count(*) from memories where project='AI-Lab' and status='approved'
                     and (valid_until is null or valid_until>date('now'))""").fetchone()[0]
    return f'🧠 Kairos 已收到你的查詢\nAI-Lab · Schema 5\n{n} 場會議 · {m} 則訊息\n有效專案記憶 {a} 筆\n本次未呼叫 AI'

def sign(secret,data):
    return base64.b64encode(hmac.digest(secret,data,'sha256')).decode()

def reply(token,rt,msg):
    conn=http.client.HTTPSConnection('api.line.me',timeout=6)
    try:
        data=json.dumps(dict(replyToken=rt,messages=[dict(type='text',text=msg)])).encode()
        conn.request('POST','/v2/bot/message/reply',data,{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        resp=conn.getresponse()
        print('LINE reply HTTP',resp.status,flush=True)
    finally:conn.close()

import fcntl,secrets,time,os,shutil,uuid
import kairos046 as k
import roster,council
PROJECT='AI-Lab'

def memory(c,topic):
    a=[m for m in k.context(c,PROJECT,'Claude',topic) if m['id']==4 and m['scope']=='project' and m['key']=='memory.version.atomic_update']
    k.require(len(a)==1,'M4')
    return a

def push(token,uid,msg):
    conn=http.client.HTTPSConnection('api.line.me',timeout=8)
    try:
        data=json.dumps(dict(to=uid,messages=[dict(type='text',text=msg)])).encode()
        conn.request('POST','/v2/bot/message/push',data,{'Authorization':'Bearer '+token,'Content-Type':'application/json','X-Line-Retry-Key':str(uuid.uuid4())})
        print('LINE push HTTP',conn.getresponse().status)
    finally:conn.close()

class Chair:
    def __init__(self,live,send):
        self.live=live
        self.send=send
        self.draft=None
        self.state='尚未開始'
        self.used=False
    def command(self,cmd):
        if cmd in ('狀態','/status'):return status(DB)
        if cmd=='進度':return self.state
        if cmd=='取消':
            self.draft=None
            return '已清除待確認草稿。執行中的會議不受影響。'
        if self.used:return self.state+'\n本次服務只允許一場。'
        if cmd=='成員':
            return ('可選成員（首位主持）\n'+'\n'.join(roster.describe(p) for p in roster.read().values() if p['enabled'] and p['line']))[:1800]
        if cmd=='流程':return '快議＝各自提案＋總結。盲評＝至少三個不同後端，交叉互評隱去署名、不看自己。圓桌＝具名互評。例：盲評 @Claude,Codex,Grok 如何設計備份？'
        if re.match(r'^(圓桌|盲評|快議)\s',cmd):
            style={v:k for k,v in council.STYLES.items()}[cmd[:2]]
            self.draft=None
            topic=cmd[3:].strip()
            members=roster.DEFAULT
            if topic.startswith('@'):
                parts=topic[1:].split(None,1)
                if len(parts)!=2 or topic[1].isspace():return '請在 @ 後緊接名單，用空格或換行分開議題。例：快議 @Claude,Codex 如何備份？'
                members,topic=parts
                members=members.replace('，',',')
                topic=topic.strip()
            if not 1<=len(topic)<=400 or topic!=k.clean(topic):return '請輸入 1–400 字的議題'
            try:cfg=council.prepare(roster.compile_plan('roundtable',members,line=True),style)
            except ValueError:return '請傳「成員」核對名單。盲評至少三個不同後端，其餘 2–8 席。'
            cfg['line_m4']=True
            cfg['profile']=k.PROFILE
            with contextlib.closing(sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)) as c:
                memo=memory(c,topic)
            code=secrets.token_hex(4)
            self.draft=code,time.monotonic()+180,topic,memo,cfg
            note='真實模式，可能計費。' if self.live else '預演模式，確認後也不會呼叫 AI 或建立會議。'
            card=(note+f"\nAI-Lab {council.describe(cfg)} · {len(cfg['steps'])} 次呼叫 · {cfg['host']} 主持\n"+roster.details(cfg)+
                '\n議題：'+topic+'\n議題、版本資訊、M4 及本場發言提供給上述服務，內容寫入 SQLite、Room，總結節錄傳至 LINE。\nM4：'+memo[0]['content']+
                '\n3 分鐘內回覆「確認 '+code+'」或「取消」')
            if len(card.encode('utf-16-le'))>9800:
                self.draft=None
                return '預覽過長，請縮短議題或減少成員'
            return card
        if cmd.startswith('確認 '):
            d=self.draft
            if not d or time.monotonic()>d[1] or cmd!='確認 '+d[0]:return '確認碼無效或已過期'
            self.draft=None
            if not self.live:return '預演成功，0 次模型呼叫，未建立會議。'
            self.used=True
            self.sid=secrets.token_hex(8)
            self.state='檢查環境 '+self.sid
            self.thread=threading.Thread(target=self.run,args=d[2:],daemon=False)
            self.thread.start()
            return '確認已受理 '+self.sid+'，傳「進度」查詢。'
        return '傳「成員」、「狀態」、「進度」或「圓桌 @Claude,Grok 議題」。取消僅適用草稿。'
    def run(self,topic,memo,cfg):
        try:
            with (DB.parent/'.chair.lock').open('a') as lock, contextlib.closing(sqlite3.connect(DB.resolve().as_uri()+'?mode=rw',uri=True)) as c:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                c.execute('pragma foreign_keys=on')
                k.gateway.check(c)
                roster.check_live(cfg,line=True)
                key=k.preflight({s['agent']['adapter'] for s in cfg['steps']})
                total=len(cfg['steps'])
                k.require(memory(c,topic)==memo,'預覽已變更')
                sid=self.sid
                def record(who,text):
                    with c:
                        if who=='User':c.execute('insert into meetings(sid,project) values(?,?)',(sid,PROJECT))
                        seq=c.execute('insert into lab_v1(sid,who,body) values(?,?,?)',(sid,who,text)).lastrowid
                        if who=='User':c.execute('insert into runs(first_seq,spec) values(?,?)',(seq,json.dumps(cfg,ensure_ascii=False)))
                    msg=dict(ref=f'{sid}-{seq}',body=k.room_text(text,seq),to='all',type='message',**{'from':who})
                    mid=k.room(key,msg=msg)['id']
                    k.require(any(m['id']==mid and all(m.get(a)==v for a,v in msg.items()) for m in k.room(key,mid-1)['messages']),'Room 回讀')
                    with c:c.execute('update lab_v1 set published=1 where seq=?',(seq,))
                record('User',topic)
                for i,step in enumerate(cfg['steps']):
                    who=step['who']
                    self.state=f"{sid} · {i}/{total} 完成，準備 {who} {step['label']}"
                    print(self.state,flush=True)
                    k.require(memory(c,topic)==memo,'M4 變動')
                    _,h=k.current(c,sid)
                    info=dict(memory=memo,discussion=council.discussion(cfg,h,i),topic=topic,mode='roundtable')
                    info['版本化功能清單']=cfg['profile']
                    def invoke():
                        return k.final_answer(sid,h,step,info,'') if i==total-1 else k.ask(step,info,'',False)
                    body=council.call(c,cfg,h,i,info,invoke)
                    record(who,body)
                    council.recorded(c,cfg,h,i)
                self.state=f'完成 {total}/{total} · '+sid
                result=self.state+'\n'+body[:900]+('…（節錄）' if len(body)>900 else '')
        except Exception as exc:
            self.state='已停止 · '+self.state+' · '+type(exc).__name__+'，請在 Mac 檢查，未自動重試。'
            result=self.state
        print(self.state,flush=True)
        try:self.send(result)
        except Exception:print('推播失敗，請傳「進度」')
def worker(q,token,chair):
    while True:
        rt,cmd=q.get()
        try:
            try:msg=chair.command(cmd)
            except Exception:msg='請在 Mac 檢查 Schema 5、M4 與服務狀態'
            reply(token,rt,msg)
        except Exception:print('回覆失敗，請查詢進度，不要重送確認。')
        finally:q.task_done()

def read_body(h):
    enc=h.headers.get('Transfer-Encoding','').lower()
    sizes=h.headers.get_all('Content-Length',[])
    if enc=='chunked' and not sizes:
        data=bytearray()
        for _ in range(1024):
            line=h.rfile.readline(100)
            if not re.fullmatch(rb'[0-9A-Fa-f]{1,8}\r\n',line):raise ValueError()
            n=int(line,16)
            if len(data)+n>MAX:raise ValueError()
            data.extend(h.rfile.read(n))
            if h.rfile.read(2)!=b'\r\n':raise ValueError()
            if not n:return bytes(data)
        raise ValueError()
    if enc or len(sizes)!=1 or not sizes[0].isdigit():raise ValueError()
    n=int(sizes[0])
    if not 0<n<=MAX:raise ValueError()
    data=h.rfile.read(n)
    if len(data)!=n:raise ValueError()
    return data

def server(secret,uid,q,port):
    seen={}
    class Handler(BaseHTTPRequestHandler):
        timeout=5
        def log_message(self,*args):pass
        def finish_code(self,code):
            self.send_response(code)
            self.send_header('Content-Length','0')
            self.end_headers()
        def do_POST(self):
            if self.path!='/webhook':return self.finish_code(404)
            try:
                data=read_body(self)
                sig=self.headers.get('X-Line-Signature','')
                if not sig.isascii() or not hmac.compare_digest(sign(secret,data),sig):
                    return self.finish_code(403)
                events=json.loads(data)['events']
                if not isinstance(events,list):raise ValueError()
                if not events:print('Webhook 驗簽 PASS',flush=True)
                for event in events:
                    src=event.get('source',{})
                    if src.get('type')!='user' or src.get('userId')!=uid:continue
                    msg=event.get('message',{})
                    if event.get('type')!='message' or msg.get('type')!='text':continue
                    key=event['webhookEventId']
                    if key in seen:continue
                    cmd=msg['text'].strip()
                    if not cmd or len(cmd)>500:continue
                    q.put_nowait((event['replyToken'],cmd))
                    seen[key]=True
                    if len(seen)>2048:seen.pop(next(iter(seen)))
                    print('本人私訊已驗證，已排入回覆',flush=True)
            except queue.Full:return self.finish_code(503)
            except Exception:return self.finish_code(400)
            self.finish_code(200)
    return HTTPServer(('127.0.0.1',port),Handler)

def test():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'mock.db'
        with contextlib.closing(sqlite3.connect(p)) as c:
            c.executescript("""PRAGMA user_version=5;
            create table meetings(sid,project);create table lab_v1(sid);
            create table memories(project,status,valid_until);
            insert into meetings values(1,'AI-Lab'),(2,'Other');
            insert into lab_v1 values(1),(1),(2);
            insert into memories values('AI-Lab','approved',null),('Other','approved',null),('AI-Lab','candidate',null);""")
        before=p.read_bytes()
        if '1 場會議 · 2 則訊息\n有效專案記憶 1 筆' not in status(p) or before!=p.read_bytes():raise ValueError()
    q=queue.Queue()
    with server(b'abc','owner',q,0) as s:
        threading.Thread(target=s.serve_forever,daemon=True).start()
        def send(events,expected=200,secret=b'abc',chunk=False):
            b=json.dumps(dict(events=events)).encode()
            c=http.client.HTTPConnection(*s.server_address,timeout=3)
            try:
                c.request('POST','/webhook',[b] if chunk else b,{'X-Line-Signature':sign(secret,b)},encode_chunked=chunk)
                if c.getresponse().status!=expected:raise ValueError()
            finally:c.close()
        def event(kind,user,key):
            return dict(type='message',source=dict(type=kind,userId=user),message=dict(type='text',text='狀態'),webhookEventId=key,replyToken='test')
        good=event('user','owner','a')
        send([]);send([good],403,b'bad')
        send([event('group','owner','b'),event('user','other','c')])
        if not q.empty():raise ValueError()
        send([good],chunk=True);send([good])
        if q.qsize()!=1 or q.get()!=('test','狀態'):raise ValueError()
        s.shutdown()
    print('SELFTEST PASS · 未使用真實金鑰、資料庫或 LINE API')

def main():
    os.umask(0o077)
    if sys.argv[1:]==['--test']:return test()
    if sys.argv[1:] not in ([],['--live']):sys.exit('使用 --test 或 --live')
    live='--live' in sys.argv
    print('真實模式：允許一場 LINE 確認的圓桌' if live else '預演模式：不呼叫模型')
    if not sys.stdin.isatty():sys.exit('請在本機互動終端機執行')
    print('本機預覽 · AI-Lab'+status(DB).split('AI-Lab')[-1])
    secret=getpass.getpass('Channel secret > ').strip().encode()
    token=getpass.getpass('Channel access token > ').strip()
    uid=getpass.getpass('Your user ID > ').strip()
    if not secret or not token or not re.fullmatch(r'U[0-9a-fA-F]{32}',uid):sys.exit('欄位缺漏或 Your user ID 格式不符')
    q=queue.Queue(32)
    with server(secret,uid,q,8787) as s:
        threading.Thread(target=worker,args=(q,token,Chair(live,lambda msg:push(token,uid,msg))),daemon=True).start()
        print('READY · http://127.0.0.1:8787/webhook · Ctrl+C 停止')
        s.serve_forever()
