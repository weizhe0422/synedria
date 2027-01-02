import unittest,contextlib,time,json,hashlib,hmac,sqlite3,threading,http.client,tempfile,os
from pathlib import Path
from unittest.mock import patch
import test_release,studio,engine as e,kairos046 as k,roster,teams,knowledge,vault,channels,manager
class V1(unittest.TestCase):
    setUp=test_release.Live.setUp
    setUpBase=test_release.Live.setUpBase
    command=test_release.Live.command
    start=test_release.Live.start
    draft=test_release.Live.draft
    runjob=test_release.Live.runjob
    def ui(self,op,**kw):return studio.api(self.db,self.u,False,dict(op=op,**kw))
    def test_screenshot(self):
        q='Kairos 是否值得加入 Kimi？\n請先確認你實際收到的團隊資訊：\n1. 本場有哪些 Agent？\n2. 各自的專業角色為何？\n3. 你自己的職責是什麼？\n4. 本場收到哪些已核准的記憶？\n接著分析現有團隊的能力缺口，以及 Kimi 是否具有足夠的互補性。'
        self.assertFalse(knowledge.select(self.db,e.P,q))
        self.assertTrue(knowledge.select(self.db,e.P,'交易原子性，請引用已核准的相關記憶。'))
    def test_auto(self):
        sid=self.start('自動 4 程式測試與風險')
        self.runjob(sid)
        self.assertEqual(self.ask.call_count,4)
        self.assertNotIn('Sherlock',k.current(self.db,sid)[0]['roster'])
    def test_blind_alias(self):
        roster.manage(['edit','Ray','--line','on'])
        chosen=self.ui('choose',topic='風險',limit=5)
        self.assertFalse({'Grok','Ray'}<={x['name'] for x in chosen})
    def test_team(self):
        sid=self.start('分工 建立備份規格')
        self.runjob(sid)
        self.assertEqual(self.ask.call_count,5)
        self.assertIn('assignment',self.ask.call_args_list[1].args[1])
        self.assertIn('待查',self.command('驗收 '+sid)['text'])
    def test_debate(self):
        self.runjob(self.start('辯論 如何保護資料'))
        self.assertEqual(self.ask.call_count,4)
    def test_continue(self):
        sid=self.start()
        self.runjob(sid)
        num=self.ui('state')['jobs'][0]['num']
        for op in ['全文','驗收','報告','延續','轉辯論']:
            reply=self.command(op+' '+num)['text']
            self.assertNotIn('找不到',reply)
            if op in ('延續','轉辯論'):self.assertIn('前場 '+sid,reply)
        self.assertEqual(self.ask.call_count,5)
    def test_studio_http(self):
        with studio.server(self.u,False,0) as s:
            threading.Thread(target=s.serve_forever,daemon=True).start()
            def req(t):
                with contextlib.closing(http.client.HTTPConnection(*s.server_address,timeout=4)) as c:
                    c.request('POST','/api','{"op":"state"}',{'Content-Type':'application/json','Authorization':'Bearer '+t})
                    r=c.getresponse()
                    return r.status,json.loads(r.read())
            self.assertEqual(req('bad')[0],403)
            t=studio.token()
            self.assertEqual(req(t)[1]['project'],'AI-Lab')
            studio.token(True)
            self.assertEqual(req(t)[0],403)
            s.shutdown()
    def test_studio_candidate(self):
        self.ui('candidate',key='team.kimi',body='測試用')
        m=self.ui('state')['memories'][0]
        self.ui('review',action='approve',**m)
        self.assertRaises(ValueError,self.ui,'review',action='reject',**m)
        self.assertEqual(self.ui('state')['memories'][0]['status'],'approved')
    def test_agent(self):
        p=roster.read()['Grok']
        self.ui('agent',data=dict(p,name='Eagle',role='核對文件'),old=None)
        self.assertEqual(roster.read()['Eagle']['role'],'核對文件')
        self.assertRaises(ValueError,self.ui,'agent',data=dict(p,role='篡改'),old=dict(p,role='舊資料'))
    def test_backup_restore(self):
        self.runjob(self.start())
        e.deliver(self.db,self.u,lambda *a:200)
        src=vault.snapshot()
        digest=k.export(self.db)
        with tempfile.TemporaryDirectory() as td,patch.object(k,'DB',Path(td)),patch.object(k,'FILE',Path(td)/'kairos.db'),patch.object(roster,'DIR',Path(td)/'config'/'agents'),patch('builtins.input',return_value='RESTORE'):
            vault.restore(src)
            with e.db() as c:self.assertEqual(digest,k.verify(c))
            self.assertRaises(ValueError,vault.restore,src)
    def test_tamper(self):
        src=vault.snapshot()
        (src/'agents/Grok.json').unlink()
        self.assertRaises(ValueError,vault.inspect,src)
    def test_queued(self):
        self.start()
        self.assertRaises(ValueError,vault.snapshot)
    def test_cross_channel(self):
        code=self.draft()
        self.assertIn('原入口',e.handle(self.db,self.u,'1x',code,True,'Studio')['text'])
        self.assertFalse(e.claim(self.db,self.u))
    def test_telegram(self):
        cfg=dict(owner='1',webhook_secret='secret')
        body=b'{"update_id":1,"message":{"from":{"id":1},"chat":{"id":1,"type":"private"},"text":"hello"}}'
        self.assertRaises(ValueError,channels.parse,'telegram',cfg,{},body)
        h={'X-Telegram-Bot-Api-Secret-Token':'secret'}
        self.assertTrue(channels.parse('telegram',cfg,h,body)[0])
        self.assertFalse(channels.parse('telegram',cfg,h,body.replace(b'private',b'group'))[0])
    def test_slack(self):
        stamp=str(int(time.time()))
        body=b'{"team_id":"t","event_id":"e","event":{"type":"message","user":"u","text":"hi","channel_type":"im","channel":"d"}}'
        sig=hmac.new(b'x',b'v0:'+stamp.encode()+b':'+body,hashlib.sha256).hexdigest()
        cfg=dict(team='t',owner='u',signing_secret='x')
        h={'X-Slack-Request-Timestamp':stamp,'X-Slack-Signature':'v0='+sig}
        self.assertTrue(channels.parse('slack',cfg,h,body)[0])
        self.assertRaises(ValueError,channels.parse,'slack',cfg,h,body+b' ')
    def test_meta(self):
        b=b'{"object":"page","entry":[{"id":"p","messaging":[{"sender":{"id":"u"},"recipient":{"id":"p"},"message":{"mid":"x","text":"hi"}}]}]}'
        cfg=dict(page='p',owner='u',app_secret='secret')
        h={'X-Hub-Signature-256':'sha256='+hmac.new(b'secret',b,hashlib.sha256).hexdigest()}
        self.assertTrue(channels.parse('messenger',cfg,h,b)[0])
        self.assertFalse(channels.parse('messenger',dict(cfg,owner='z'),h,b)[0])
    def test_discord(self):
        try:from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        except ImportError:self.skipTest('未啟用 Discord 選配套件')
        from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
        p=Ed25519PrivateKey.generate()
        ts=str(int(time.time()))
        b=b'{"type":2,"id":"x","context":1,"user":{"id":"u"},"application_id":"a","data":{"name":"kairos","options":[{"value":"status"}]}}'
        h={'X-Signature-Timestamp':ts,'X-Signature-Ed25519':p.sign(ts.encode()+b).hex()}
        cfg=dict(owner='u',public_key=p.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),application_id='a')
        self.assertTrue(channels.parse('discord',cfg,h,b)[0])
        self.assertRaises(ValueError,channels.parse,'discord',dict(cfg,owner='bad'),h,b)

    def test_comparison(self):
        import compare
        ids=[self.start(),self.start()]
        for sid in ids:self.runjob(sid)
        out=compare.build(ids)
        self.assertTrue((out/'score.csv').exists())
        self.assertEqual(len(json.loads((out/'key.json').read_text())),2)
    def test_new_cannot_reuse_draft(self):
        cmd=self.draft()
        with self.db:
            sid,raw=self.db.execute("select id,result from jobs where mode='draft46'").fetchone()
            meta=json.loads(raw);meta.pop('entry')
            self.db.execute('update jobs set result=? where id=?',(json.dumps(meta),sid))
        self.assertIn('舊版',self.command(cmd)['text'])
        self.assertFalse(e.claim(self.db,self.u))
