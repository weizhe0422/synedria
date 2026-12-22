"""Owner-only LINE webhook. Persist confirmed work before acknowledging the event."""
import contextlib,hashlib,hmac,http.client,json,queue,re,threading,time,uuid,os,sys,signal,fcntl
from http.server import BaseHTTPRequestHandler,HTTPServer
import engine as e, kairos046 as k, gateway040 as g
from wire import read_body,sign

def send(token,uid,message,reply=None,key=None):
    conn=http.client.HTTPSConnection('api.line.me',timeout=7)
    try:
        path='reply' if reply else 'push'
        data=dict(messages=[message])
        data.update(dict(replyToken=reply) if reply else dict(to=uid))
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
        if not reply:headers['X-Line-Retry-Key']=key or str(uuid.uuid4())
        conn.request('POST','/v2/bot/message/'+path,e.dump(data).encode(),headers)
        r=conn.getresponse()
        if r.status==409 and not r.getheader('x-line-accepted-request-id'):return 400
        return r.status
    finally:conn.close()

def event(c,uid,x,live):
    src=x.get('source',{})
    if src.get('type')!='user' or src.get('userId')!=uid or x.get('mode')=='standby':return
    if x.get('type')=='postback':
        value=x.get('postback',{}).get('data','')
        if not value.startswith('k46:'):return
        cmd=value[4:]
    elif x.get('type')=='message' and x.get('message',{}).get('type')=='text':
        cmd=x['message']['text']
    else:return
    if not x.get('webhookEventId') or not x.get('replyToken'):return
    if len(cmd)>1500:return e.message('指令過長，議題請限 1200 字。')
    try:return e.handle(c,uid,x['webhookEventId'],cmd,live)
    except ValueError as err:
        if str(err)=='身分未綁定或已撤銷':return
        if '預覽過長' in str(err) or '議題限' in str(err):return e.message(str(err))
        return e.message('未執行，請核對「成員」、議題與記憶。盲評至少三個不同後端，每場上限 12 次。')
def server(secret,uid,q,live,port=8787):
    class Handler(BaseHTTPRequestHandler):
        timeout=5
        def log_message(self,*args):pass
        def finish_code(self,code):
            self.send_response(code)
            self.send_header('Content-Length','0')
            self.end_headers()
        def do_GET(self):
            if self.path.startswith('/im/'):
                import channels
                return channels.receive(self,uid,live,q)
            return self.finish_code(404)
        def do_POST(self):
            if self.path.startswith('/im/'):
                import channels
                return channels.receive(self,uid,live,q)
            if self.path!='/webhook':return self.finish_code(404)
            try:
                body=read_body(self)
                sig=self.headers.get('X-Line-Signature','')
                if not sig.isascii() or not hmac.compare_digest(sig,sign(secret,body)):return self.finish_code(403)
                events=json.loads(body)['events']
                if not isinstance(events,list):return self.finish_code(400)
                if not events:print('Webhook 驗簽 PASS',flush=True)
                with e.db() as c:
                    for x in events:
                        if q.full():return self.finish_code(503)
                        msg=event(c,uid,x,live)
                        if msg:q.put_nowait((x['replyToken'],msg))
            except (ValueError,KeyError,TypeError):return self.finish_code(400)
            except Exception as err:
                print('Webhook',type(err).__name__,flush=True)
                return self.finish_code(503)
            self.finish_code(200)
    return HTTPServer(('127.0.0.1',port),Handler)
@contextlib.contextmanager
def lock(name,wait=0):
    with (k.DB/name).open('a') as f:
        deadline=time.monotonic()+wait
        while True:
            try:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic()>=deadline:raise
                time.sleep(.01)
        yield

def loop(secret,token,uid,live):
    q=queue.Queue(64)
    stop=threading.Event()
    def respond():
        while not stop.is_set() or not q.empty():
            try:record=q.get(timeout=.4)
            except queue.Empty:continue
            if len(record)==4:
                import channels
                try:channels.reply(record)
                except Exception:print('IM reply failed',flush=True)
                continue
            rt,msg=record
            try:print('LINE reply HTTP',send(token,uid,msg,reply=rt),flush=True)
            except Exception as err:print('LINE reply',type(err).__name__,flush=True)
    def work():
        with e.db() as c:
            while not stop.wait(.7):
                try:
                    with lock('.chair.lock'):
                        sid=e.claim(c,uid)
                        if sid and not e.execute(c,uid,sid):
                            try:send(token,uid,e.message('已停止 · '+sid+'，未自動重送。請傳「進度」。'))
                            except Exception:pass
                except BlockingIOError:continue
                except Exception as err:print('Worker',type(err).__name__,flush=True)
    def notify():
        with e.db() as c:
            while not stop.wait(2):
                try:e.deliver(c,uid,lambda msg,key:send(token,uid,msg,key=key))
                except Exception as err:print('Outbox',type(err).__name__,flush=True)
    with lock('.line46.lock'),server(secret.encode(),uid,q,live) as s:
        with e.db() as c:
            g.owner(c,'line',uid)
            if live:
                with lock('.chair.lock'):e.quarantine(c,uid)
        import studio,vault
        panel=studio.server(uid,live,__import__('runtime').port)
        panel.timeout=.5
        def dashboard():
            with panel:
                while not stop.is_set():panel.handle_request()
        signal.signal(signal.SIGTERM,lambda *_:stop.set())
        signal.signal(signal.SIGINT,lambda *_:stop.set())
        threads=[threading.Thread(target=fn,daemon=False) for fn in ([dashboard,respond,lambda:vault.scheduled(stop)]+([work,notify] if live else []))]
        for t in threads:t.start()
        s.timeout=.5
        print('READY · http://127.0.0.1:8787/webhook · '+('真實模式' if live else '預演'),flush=True)
        try:
            while not stop.is_set() and all(t.is_alive() for t in threads):s.handle_request()
        finally:
            stop.set()
            for t in threads:t.join()
