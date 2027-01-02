import strategy
import research
"""Private Studio, bound only to loopback. No HTTP administration on the webhook port."""
import observatory as obs
import runtime,os,secrets,json,re,hmac,contextlib,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import engine as e, kairos046 as k, roster,line046 as line,knowledge,teams,vault,gateway040 as g
from gateway040 import need

def token(rotate=False):
    p=k.ROOT/'config'/'studio.token'
    if rotate or not p.exists():
        import manager
        manager.save(p,secrets.token_urlsafe(32).encode())
    need(not p.is_symlink() and p.stat().st_mode&0o077==0,'請修正 studio.token 權限')
    t=p.read_text().strip()
    need(len(t)>=40,'請重設登入碼')
    return t

def state(c,uid,live):
    who=g.owner(c,runtime.identity(uid),uid)
    agents=[dict(**x,availability=roster.availability(x)) for x in roster.read().values()]
    jobs=[dict(num=f'K{n:03}',id=sid,topic=q,state=__import__('reliability').display_state(s,json.loads(raw)),environment=json.loads(raw).get('environment',json.loads(raw).get('cfg',{}).get('runtime',{})),status=json.loads(raw)['status'],checks=json.loads(raw).get('checks',{}))
       for n,sid,q,s,raw in c.execute("select rowid,id,topic,state,result from jobs where identity_id=? and project=? and mode='line46' order by rowid desc limit 80",(who,e.P))]
    meetings=[dict(id=sid,title=t,ts=ts,count=n) for sid,t,ts,n in c.execute("""select l.sid,l.body,l.created,a.n from lab_v1 l join
      (select sid,min(seq) as first,max(seq) as last,count(*) n from lab_v1 join meetings using(sid) where project=? group by sid) a on l.seq=a.first order by a.last desc""",(e.P,))]
    memories=[dict(id=i,key=key,body=b,origin=o,status=s,until=u,ref=r,base=base,reviewer=by,at=at,
        version=k.revision(c,(e.P,'project',key)),expected=rev) for i,key,b,o,s,u,r,base,by,at,rev in
        c.execute("select id,fact_key,content,origin,status,valid_until,source_ref,supersedes,reviewed_by,reviewed_at,expected_revision from memories where project=? and scope='project' order by id desc",(e.P,))]
    snaps=[dict(name=d.name,ts=int(d.stat().st_mtime),rehearsed=vault.rehearsed(d)) for d in vault.latest()[:8]]
    import insights
    return dict(strategies=strategy.library(c,e.P,who),safety=insights.safety(c),health=insights.health(c,e.P,who),discord_enabled=getattr(runtime,'discord_enabled',False),reviews=__import__("followup").queue(c,e.P,who),schema=c.execute('pragma user_version').fetchone()[0],preferences=runtime.prefs,templates=__import__('extension').templates(),environment=runtime.service(),agents=agents,jobs=jobs,meetings=meetings,memories=memories,backups=snaps,live=live,project=e.P)
def api(c,uid,live,x):
    import session
    owner=g.owner(c,runtime.identity(uid),uid)
    op=x['op']
    if op=='proposal':
        with obs.store() as db:
            row=db.execute("select author,topic from requests where project=? and id=? and status='pending'",(e.P,x['id'])).fetchone()
            need(row,'提案已變動')
            return dict(author=row[0],topic=row[1])
    import insights
    if op=='reflect6':return strategy.view(c,e.P,owner,x['id'])
    if op=='strategy6':return strategy.record(c,e.P,owner,x)
    if op=='report5':return insights.packet(c,e.P,owner,x['id'])
    if op=='record5':return insights.record(c,e.P,owner,x)
    if op=='accept_restore':
        with line.lock('.chair.lock',wait=.3):
            marker=insights.restore_notice()
            need(marker and marker==x.get('notice') and x.get('confirmed') is True,'還原點已改變')
            insights.integrity(c)
            (k.DB/'restore-notice.json').unlink()
            return True
    if op=='research_tools':return research.catalog()
    if op=='research':return research.run(e.P,owner,x['tool'],x['query'],x.get('consent'))
    if op=='sources':
        row=c.execute('select spec from runs join lab_v1 on seq=first_seq join meetings using(sid) where project=? and sid=?',(e.P,x['id'])).fetchone()
        return json.loads(row[0]).get('research',[]) if row else []
    if op=='close_job':return __import__('reliability').close_job(c,e.P,owner,x)
    if op=='inspect_job':return __import__('reliability').inspect(c,e.P,owner,x['id'])
    if op=='resolve_seat':return __import__('reliability').enqueue(c,e.P,owner,x)
    if op=='fleet':return __import__('fleet').board(c,e.P,owner)
    if op=='reviews':return __import__('followup').queue(c,e.P,owner)
    if op=='case':return __import__('incidents').api(c,e.P,owner,x)
    if op=='panel':return session.panel(c,e.P,owner,x['id'])
    if op=='control':return session.control(c,e.P,owner,x)
    if op=='state':return state(c,uid,live)
    if op=='read':
        rows=c.execute('select seq,who,body,created,published from lab_v1 join meetings using(sid) where project=? and sid=? order by seq',(e.P,x['id'])).fetchall()
        need(rows,'找不到會議')
        return [dict(seq=i,who=w,text=b,time=t,published=p) for i,w,b,t,p in rows]
    if op=='audit':return __import__('public_api').dispatch(c,uid,live,x)
    if op=='search':return __import__('extension').search(c,e.P,x['query'])
    if op=='choose':return teams.suggest(x['topic'],int(x['limit']))
    if op=='command':return e.handle(c,uid,'studio:'+secrets.token_hex(16),x['text'],live,'Studio',
        replay=x.get('replay'),reflect=x.get('reflect'),strategy_id=x.get('strategy_id'),research_ids=x.get('research_ids'),parent=x.get('parent'),incident=x.get('incident'),language=x.get('language','auto'),budget=x.get('memory_budget','standard'))
    if op=='drill7':
        src=next((d for d in vault.latest() if d.name==x.get('name') and not d.is_symlink()),None)
        need(src,'Snapshot not found')
        return vault.rehearse(src,e.P)
    if op=='grade7':return strategy.grade(c,e.P,owner,x)
    if op=='backup':return str(vault.snapshot())
    with line.lock('.chair.lock',wait=.3):
        if op=='decision':return session.decision(c,e.P,owner,x)
        if op=='agent':
            p=roster.validate(x['data'])
            old=roster.read().get(p['name'])
            need(old==x['old'],'資料已變更，請重整')
            if old and old["adapter"]=="plugin":need(old["model"]==p["model"],"請從 CLI 設定 plugin")
            if old:need(p['adapter']==old['adapter'] and p['endpoint']==old['endpoint'],'請新增成員以更換後端')
            else:need(p['adapter'] not in ('chat','plugin'),'新供應商網址請在 Mac 端設定')
            roster.save(p,old is None)
            return '已儲存'
        if op=='candidate':
            with g.transaction(c):k.propose(c,e.P,'project',x['key'],x['body'],x.get('seq'))
            return '已送審'
        if op=='review':
            need(x['action'] in ('approve','reject','revoke','rebase'),'未知動作')
            row=c.execute("select fact_key,content,status,expected_revision from memories where project=? and scope='project' and id=?",(e.P,x['id'])).fetchone()
            need(row and list(row)==[x['key'],x['body'],x['status'],x['expected']] and k.revision(c,(e.P,'project',row[0]))==x['version'],'已變更，請重整複審')
            k.review(c,e.P,x['id'],x['action'],human=True)
            return '已更新'
    raise ValueError('未知指令')
def server(uid,live,port=8791):
    token()
    class Handler(BaseHTTPRequestHandler):
        timeout=8
        def log_message(self,*args):pass
        def send(self,code,body,mime='application/json; charset=utf-8'):
            b=body if isinstance(body,bytes) else e.dump(body).encode()
            self.send_response(code)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(b)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'")
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.end_headers()
            self.wfile.write(b)
        def do_GET(self):
            f={'/locale.js':('locale.js','text/javascript'),'/owl-icon.svg':('owl-icon.svg','image/svg+xml'),'/synedria.svg':('synedria.svg','image/svg+xml'),'/':('studio.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}.get(self.path)
            if not f:return self.send(404,{})
            self.send(200,Path(__file__).with_name(f[0]).read_bytes(),f[1]+'; charset=utf-8')
        def do_POST(self):
            if self.path not in ('/api','/api/v2'):return self.send(404,{})
            value=self.headers.get('Authorization','')
            principal=('owner','owner') if value.isascii() and hmac.compare_digest(value,'Bearer '+token()) else obs.authenticate(e.P,value)
            if not principal:return self.send(403,{'error':'請核對 Studio 登入碼'})
            try:
                need(self.headers.get_content_type()=='application/json','格式錯誤')
                n=int(self.headers.get('Content-Length','0'))
                need(0<n<=131072,'輸入太長')
                data=json.loads(self.rfile.read(n))
                with e.db() as c:
                    user,role=principal
                    op=data['op']
                    if role!='owner' and (self.path!='/api' or op not in ('state','observe','submit') or (op=='submit' and role!='proposer')):
                        return self.send(403,{'error':'權限不足'})
                    if op=='state' and role!='owner':
                        answer=dict(role=role)
                    elif op=='observe':
                        answer=obs.report(c,e.P,g.owner(c,runtime.identity(uid),uid),user,role,data.get('scope','all'))
                    elif op in ('submit','resolve','rule'):
                        answer=obs.control(e.P,user,role,data)
                    elif op=='route':answer=obs.route(e.P,data['topic'])
                    elif self.path=='/api/v2':
                        import public_api
                        answer=public_api.dispatch(c,uid,live,data)
                    else:answer=api(c,uid,live,data)
                self.send(200,answer)
            except BlockingIOError:self.send(409,{'error':'會議或備份執行中，請待完成後再異動'})
            except ValueError as ex:self.send(400,{'error':str(ex)[:140]})
            except Exception as ex:self.send(400,{'error':'未完成 · '+type(ex).__name__})
    return ThreadingHTTPServer((runtime.bind,port),Handler)
