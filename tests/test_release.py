import unittest,contextlib,sqlite3,time,json,threading,http.client,queue,io,plistlib
from unittest.mock import patch
import engine as e, gateway040 as g, kairos046 as k, line046 as line,knowledge,test_agents, manager
class Live(unittest.TestCase):
    setUpBase=test_agents.AgentTest.setUp
    def setUp(self):
        self.setUpBase()
        self.u='U'+'a'*32
        mock_uid=patch.object(manager.getpass,'getpass',return_value=self.u)
        mock_uid.start()
        self.addCleanup(mock_uid.stop)
        g.identity(self.db,'line',self.u,True)
        self.n=0
        ask=patch.object(k,'ask',return_value='**結論**\n通過\n'+('甲'*5500))
        self.ask=ask.start()
        self.addCleanup(ask.stop)
    def command(self,x,eid=None,live=True):
        self.n+=1
        return e.handle(self.db,self.u,eid or 'e'+str(self.n),x,live)
    def draft(self,cmd='快議 @Claude,Codex,Gemini,Grok\nKairos 是否值得加入 Kimi？'):
        r=self.command(cmd)
        return r['quickReply']['items'][0]['action']['data'][4:]
    def start(self,cmd=None):
        code=self.draft(cmd) if cmd else self.draft()
        return self.command(code)['text'].split()[-1]
    def runjob(self,sid):
        self.assertEqual(e.claim(self.db,self.u),sid)
        self.assertTrue(e.execute(self.db,self.u,sid))
    def test_two(self):
        for _ in range(2):
            sid=self.start()
            self.runjob(sid)
            self.assertIn('5/5',self.command('進度')['text'])
            self.assertEqual(len(k.current(self.db,sid)[1]),6)
        self.assertEqual(self.ask.call_count,10)
        self.assertEqual(len(self.command('全文')['quickReply']['items']),1)
        self.assertIn('2/',self.command('報告 '+sid+' 2')['text'])
        self.assertIn('沒有',self.command('報告 1234567890abcdef')['text'])
        k.verify(self.db)
    def test_context(self):
        self.runjob(self.start())
        info=self.ask.call_args_list[0].args[1]
        self.assertEqual(info['memory'],[])
        self.assertEqual(len(info['team']['participants']),4)
        self.assertNotIn('endpoint',str(info['team']))
        self.assertEqual(len(info['discussion']),1)
        self.assertEqual(len(knowledge.select(self.db,'AI-Lab','記憶核准')),1)
        self.assertFalse(knowledge.select(self.db,'Other','M4'))
    def test_blind(self):
        self.runjob(self.start('盲評 @Claude,Codex,Gemini,Grok\n記憶核准'))
        self.assertEqual(self.ask.call_count,9)
        for a in self.ask.call_args_list:
            self.assertNotIn('participants',a.args[1]['team'])
            self.assertEqual(a.args[1]['memory'][0]['id'],4)
    def test_expiry(self):
        code=self.draft()
        with patch('time.time',return_value=time.time()+181):self.assertIn('過期',self.command(code)['text'])
        self.assertFalse(e.claim(self.db,self.u))
    def test_preview(self):
        cmd=self.command('快議 模擬',live=False)['quickReply']['items'][0]['action']['data'][4:]
        self.assertIn('預演成功',self.command(cmd,live=False)['text'])
        self.assertFalse(e.claim(self.db,self.u))
    def test_dedupe(self):
        code=self.draft()
        self.command(code,'dup')
        self.assertIsNone(self.command(code,'dup'))
        self.assertIn('無待確認',self.command(code)['text'])
        self.assertEqual(self.db.execute("select count(*) from jobs where mode='line46'").fetchone()[0],1)
    def test_old_button(self):
        code=self.draft()
        self.draft()
        self.assertIn('無效',self.command(code)['text'])
        self.assertIn('取消',self.command('取消')['text'])
    def test_change(self):
        code=self.draft('圓桌 記憶核准')
        with self.db:self.db.execute("update memories set status='revoked'")
        self.assertIn('記憶已變',self.command(code)['text'])
    def test_crash(self):
        sid=self.start()
        with e.db() as c:self.assertEqual(e.claim(c,self.u),sid)
        with e.db() as c:
            e.quarantine(c,self.u)
            self.assertFalse(e.claim(c,self.u))
        self.assertIn('unknown',self.command('進度')['text'])
        self.assertFalse(self.ask.called)
    def test_resume(self):
        sid=self.start()
        e.claim(self.db,self.u)
        self.ask.side_effect=TimeoutError()
        self.assertFalse(e.execute(self.db,self.u,sid))
        self.ask.side_effect=None
        with patch.object(manager,'config',return_value={'uid':self.u}),patch('builtins.input',return_value='GO'):
            self.assertRaises(ValueError,manager.recover,sid)
        self.assertEqual(self.ask.call_count,1)
        with patch.object(manager,'config',return_value={'uid':self.u}),patch('builtins.input',return_value='RETRY'):
            manager.recover(sid)
        self.assertEqual(self.ask.call_count,6)
    def test_staged(self):
        sid=self.start()
        self.db.execute("""create trigger fail before insert on lab_v1 when NEW.who='Claude' begin select raise(abort,'inject'); end""")
        e.claim(self.db,self.u)
        self.assertFalse(e.execute(self.db,self.u,sid))
        self.db.execute('drop trigger fail')
        with patch.object(manager,'config',return_value={'uid':self.u}),patch('builtins.input',return_value='GO'):
            manager.recover(sid)
        self.assertEqual(self.ask.call_count,5)
    def test_push(self):
        self.runjob(self.start())
        sends=[]
        def send(m,key):
            sends.append((m,key))
            return 503 if len(sends)==1 else 409
        e.deliver(self.db,self.u,send)
        with patch('time.time',return_value=time.time()+60):e.deliver(self.db,self.u,send)
        self.assertEqual(sends[0],sends[1])
        self.assertNotIn('**',sends[0][0]['text'])
        self.assertEqual(self.db.execute('select state from outbox').fetchone()[0],'sent')
    def test_server(self):
        q=queue.Queue()
        with line.server(b'xyz',self.u,q,True,0) as s:
            threading.Thread(target=s.serve_forever,daemon=True).start()
            def post(events,secret=b'xyz'):
                conn=http.client.HTTPConnection(*s.server_address,timeout=4)
                data=json.dumps(dict(events=events)).encode()
                conn.request('POST','/webhook',data,{'X-Line-Signature':line.sign(secret,data)})
                r=conn.getresponse()
                conn.close()
                return r.status
            self.assertEqual(post([]),200)
            self.assertEqual(post([],b'bad'),403)
            ev=dict(webhookEventId='1',replyToken='r',source=dict(type='user',userId=self.u),type='message',message=dict(type='text',text='快議 測試'))
            post([dict(ev,source=dict(type='group',userId=self.u)),dict(ev,source=dict(type='user',userId='other'))])
            self.assertTrue(q.empty())
            post([ev])
            data=q.get(timeout=2)[1]['quickReply']['items'][0]['action']['data']
            action=dict(ev,webhookEventId='2',type='postback',postback=dict(data=data))
            self.assertEqual(post([action,action]),200)
            self.assertEqual(q.qsize(),1)
            self.assertIn('受理',q.get()[1]['text'])
            self.assertEqual(self.db.execute("select count(*) from jobs where mode='line46'").fetchone()[0],1)
            s.shutdown()
    def test_plist(self):
        p=manager.plist('line',['python','manager.py','_serve'],k.ROOT)
        self.assertEqual(plistlib.loads(plistlib.dumps(p)),p)
        self.assertNotIn('token',str(p))
    def test_no_charge_on_room_failure(self):
        sid=self.start()
        self.assertEqual(e.claim(self.db,self.u),sid)
        with patch.object(k,'preflight',side_effect=ConnectionRefusedError):
            self.assertFalse(e.execute(self.db,self.u,sid))
        self.assertIn('8790',self.command('進度')['text'])
        self.assertIsNone(k.current(self.db,sid))
        self.assertFalse(self.ask.called)
    def test_backup_queue(self):
        sid=self.start()
        path=k.backup(self.db)
        self.assertEqual(k.inspect_copy(path),k.export(self.db))
        with sqlite3.connect(path) as c:self.assertEqual(e.claim(c,self.u),sid)
    def test_revocation(self):
        sid=self.start()
        g.identity(self.db,'line',self.u,False)
        self.assertRaises(ValueError,e.claim,self.db,self.u)
        self.assertEqual(self.db.execute("select state from jobs where id=?",(sid,)).fetchone()[0],'cancelled')
    def test_foreign(self):
        self.runjob(self.start())
        g.identity(self.db,'line','another',True)
        self.assertIn('沒有',e.handle(self.db,'another','report','全文',True)['text'])
    def test_cancelled_click(self):
        old=self.draft().split()[-1]
        new=self.draft()
        self.assertIn('無效',self.command('取消 '+old)['text'])
        self.assertIn('已受理',self.command(new)['text'])
    def test_repeat_confirm_threads(self):
        code=self.draft()
        from concurrent.futures import ThreadPoolExecutor
        def go(i):
            with e.db() as conn:return e.handle(conn,self.u,'click'+str(i),code,True)['text']
        with ThreadPoolExecutor(2) as workers:
            self.assertEqual(sum('已受理' in x for x in workers.map(go,range(2))),1)
    def test_queue_cap(self):
        for _ in range(3):self.start()
        self.assertIn('佇列已滿',self.command(self.draft())['text'])
    def test_cli_context(self):
        self.cli=test_agents.AgentTest.cli.__get__(self)
        self.cli('start','Kimi','--style','quick')
        self.assertEqual(len(self.ask.call_args_list[0].args[1]['team']['participants']),4)
    def test_failing_room_post_reconciles(self):
        real=k.room
        def crash(key,after=0,msg=None):
            result=real(key,after,msg)
            if msg:raise ConnectionRefusedError()
            return result
        sid=self.start()
        e.claim(self.db,self.u)
        with patch.object(k,'room',side_effect=crash):self.assertFalse(e.execute(self.db,self.u,sid))
        self.assertEqual(len(self.msg),1)
        with patch.object(manager,'config',return_value={'uid':self.u}),patch('builtins.input',return_value='RETRY'):
            manager.recover(sid)
        self.assertEqual(len(self.msg),6)
        self.assertEqual(self.ask.call_count,5)
    def test_revoked_or_expired(self):
        with self.db:self.db.execute("update memories set valid_until='2000-01-01'")
        self.assertFalse(knowledge.select(self.db,'AI-Lab','M4 記憶'))
    def test_changed_roster(self):
        cmd=self.draft()
        e.roster.manage(['edit','Grok','--line','off'])
        self.assertIn('變更',self.command(cmd)['text'])
        self.assertFalse(e.claim(self.db,self.u))
    def test_one_owner_wait_limit(self):
        sid=self.start()
        with patch('time.time',return_value=time.time()+3700):
            e.claim(self.db,self.u)
            self.assertFalse(e.execute(self.db,self.u,sid))
        self.assertFalse(self.ask.called)
    def test_service_start_plan(self):
        with patch.object(manager,'mac'),patch.object(manager,'config',return_value=dict(uid=self.u,tunnel='kairos')),patch.object(manager,'LOG',k.ROOT/'logs'),patch.object(manager,'port',side_effect=[False,False,True,True,True]),patch.object(manager,'roomok',return_value=True),patch.object(manager,'run_service') as service,patch.object(manager,'status'):
            manager.start(False)
            self.assertEqual([a.args[0] for a in service.call_args_list],['line','tunnel'])
            self.assertNotIn('--live',service.call_args_list[0].args[1])
    def test_port_conflict(self):
        with patch.object(manager,'mac'),patch.object(manager,'config',return_value=dict(uid=self.u,tunnel='')),patch.object(manager,'LOG',k.ROOT/'logs'),patch.object(manager,'port',return_value=True),patch.object(manager,'active',return_value=False),patch.object(manager,'run_service') as service:
            self.assertRaisesRegex(ValueError,'8787',manager.start,False)
            self.assertFalse(service.called)
    def test_prompt_order(self):
        with patch.object(manager.sys.stdin,'isatty',return_value=True),patch.object(manager.getpass,'getpass',side_effect=['secret',self.u,'token']) as ask:
            self.assertEqual(manager.credentials(),('secret','token',self.u))
            self.assertEqual([x.args[0] for x in ask.call_args_list],['1/3 Channel secret > ','2/3 Your user ID > ','3/3 Channel access token > '])
    def test_store_fields(self):
        folder=k.ROOT/'settings'
        with patch.object(manager,'CREDS',folder/'line.json'),patch.object(manager.sys.stdin,'isatty',return_value=True),patch.object(manager.getpass,'getpass',side_effect=['secret',self.u,'token']),patch('builtins.input',side_effect=['','BIND']):
            manager.setup()
            self.assertEqual(manager.config(),dict(uid=self.u,secret='secret',token='token',tunnel=''))
