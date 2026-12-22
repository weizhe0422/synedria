import contextlib, io, json, os, sqlite3, sys, tempfile, unittest, shutil, subprocess
from pathlib import Path
from unittest.mock import patch
import kairos046 as k, roster as r, legacy_fixture as line

class AgentTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        base=Path(t.name)
        def mock(*args,**kwargs):
            m=patch.object(*args,**kwargs)
            self.addCleanup(m.stop)
            return m.start()
        mock(r,'DIR',base/'config'/'agents')
        shutil.copytree(r.DEFAULTS,r.DIR)
        for name,path in dict(ROOT=base,DB=base/'database',FILE=base/'database'/'kairos.db',OUT=base/'backups').items():mock(k,name,path)
        k.DB.mkdir()
        mock(line,'DB',k.FILE)
        self.db=c=sqlite3.connect(k.FILE)
        self.addCleanup(c.close)
        k.install_schema(c)
        k.gateway.migrate(k,c,k.export(c))
        with c:
            c.execute("insert into revisions values('AI-Lab','project','memory.version.atomic_update',0)")
            c.execute("""insert into memories(id,project,scope,fact_key,content,origin,status,reviewed_by) values(4,'AI-Lab','project','memory.version.atomic_update','測試','owner_entry','approved','owner')""")
        self.msg=[]
        def room(key,after=0,msg=None):
            if msg:
                self.msg.append(dict(msg,id=len(self.msg)+1))
                return self.msg[-1]
            return {'messages':self.msg}
        mock(k,'room',room)
        mock(k,'preflight',return_value='test')
        mock(shutil,'which',return_value='test')
        r.manage(['add','Ray','--from','Grok','--role','品質','--personality','找出矛盾'])
    def cli(self,*args):
        with patch.object(sys,'argv',['k',*args]),patch('builtins.input',return_value='GO'):
            k.main()
    def test_flags(self):
        self.assertRaises(ValueError,r.compile_plan,'roundtable','Ray,Ray')
        self.assertRaises(ValueError,r.compile_plan,'roundtable','Claude,User')
        self.assertRaises(ValueError,r.compile_plan,'roundtable','Claude,Sherlock')
        self.assertRaises(ValueError,r.manage,['add','Ray','--from','Claude'])
        self.assertRaises(ValueError,r.manage,['add','../x','--from','Grok'])
        self.assertRaises(ValueError,r.manage,['add','User','--from','Claude'])
        self.assertRaises(ValueError,r.manage,['edit','Ray','--adapter','shell'])
    def test_prompt(self):
        s=r.compile_plan('roundtable','Claude,Ray')['steps'][1]
        with patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'OK',b'')) as call:
            self.assertEqual(k.ask(s,dict(memory=[]),'',False),'OK')
            cmd=call.call_args.args[0]
            self.assertEqual(cmd[0],'grok')
            for term in ['品質','找出矛盾','獨立提案','Ray']:self.assertIn(term,cmd[-1])
    def test_debate(self):
        cfg=r.compile_plan('debate','Gemini,Ray,Claude,Codex')
        self.assertEqual([s['label'] for s in cfg['steps']],['正方','反方','查核','裁決'])
        self.assertRaises(ValueError,r.compile_plan,'debate','Claude,Grok')
    def test_team(self):
        cfg=r.compile_plan('team','Claude,Codex,Ray,Gemini','Ray','Codex')
        self.assertEqual([s['who'] for s in cfg['steps']],['Ray','Claude','Gemini','Codex','Ray'])
        self.assertRaises(ValueError,r.compile_plan,'team','Claude,Ray','Ray','Ray')
    def test_start_resume(self):
        with patch.object(k,'ask',side_effect=['第一',ValueError('interrupt')]):
            self.assertRaisesRegex(ValueError,'interrupt',self.cli,'start','--mode','roundtable','--members','Claude,Ray','--host','Ray','主題')
        r.manage(['edit','Ray','--role','新職責'])
        self.assertRaisesRegex(ValueError,'設定已變動',self.cli,'resume','--retry-unknown')
        r.manage(['edit','Ray','--role','品質'])
        with patch.object(k,'ask',return_value='## 決策草案\n- 這是一條可核准的候選建議') as a:
            self.cli('resume','--retry-unknown')
            self.assertEqual(a.call_count,4)
            self.assertEqual(self.msg[-1]['from'],'Ray')
            self.cli('memory','extract')
            self.assertEqual(self.db.execute("select count(*) from memories where status='candidate'").fetchone(),(1,))
            self.cli('follow','下一個問題')
            self.assertEqual(a.call_count,9)
    def test_api(self):
        r.manage(['add','Local','--adapter','chat','--endpoint','http://127.0.0.1:11434/v1/chat/completions','--model','fake','--role','研究','--personality','客觀'])
        p=r.read()['Local']
        with patch.object(r.http.client,'HTTPConnection') as con:
            resp=con.return_value.getresponse.return_value
            resp.status=200
            resp.read.return_value=b'{"choices":[{"message":{"content":"OK"}}]}'
            self.assertEqual(r.chat(p,'Hello'),'OK')
            self.assertNotIn('Authorization',con.return_value.request.call_args.args[-1])
        self.assertRaises(ValueError,r.endpoint,'http://outside.test/v1/chat/completions')
    def test_line(self):
        a=line.Chair(False,None)
        self.assertNotIn('Ray',a.command('成員'))
        self.assertNotIn('確認 ',a.command('圓桌 @Ray,Claude 試跑'))
        self.assertIn('9 次',a.command('圓桌 試跑'))
        code=a.draft[0]
        a.command('取消')
        self.assertIn('無效',a.command('確認 '+code))
        r.manage(['edit','Ray','--line','on'])
        self.assertIn('5 次',a.command('圓桌 @Ray,Codex 試跑'))
        self.assertIn('預演成功',a.command('確認 '+a.draft[0]))
        self.assertFalse(self.msg)
    def test_line_real_mock(self):
        a=line.Chair(True,lambda msg:None)
        r.manage(['edit','Ray','--line','on'])
        with patch.object(k,'ask',return_value='測試') as ask:
            self.assertIn('7 次',a.command('圓桌 @Ray,Claude,Codex 試跑'))
            cmd='確認 '+a.draft[0]
            a.command(cmd);a.command(cmd)
            a.thread.join()
            self.assertIn('7/7',a.state)
            self.assertEqual([len(c.args[1]['discussion']) for c in ask.call_args_list],[1,1,1,4,4,4,7])
            self.assertEqual(len(self.msg),8)
            self.assertEqual(self.msg[-1]['from'],'Ray')
    def test_wizard(self):
        idx=list(r.read()).index('Grok')+1
        with patch('builtins.input',side_effect=['1',str(idx),'Scout','研究','列證據','y','']):
            r.manage([])
        self.assertEqual(r.read()['Scout']['role'],'研究')
        self.assertFalse(r.read()['Scout']['line'])
        r.manage(['disable','Scout'])
        self.assertRaises(ValueError,r.compile_plan,'roundtable','Claude,Scout')
    def test_switch_provider_blocked(self):
        self.assertRaises(ValueError,r.manage,['edit','Ray','--adapter','Claude'])
    def test_max_agents(self):
        for i in range(4):r.manage(['add','N'+str(i),'--from','Codex'])
        cfg=r.compile_plan('roundtable','Claude,Codex,Gemini,Grok,N0,N1,N2,N3')
        self.assertEqual(len(cfg['steps']),17)
        self.assertRaises(ValueError,r.compile_plan,'roundtable',','.join(cfg['roster'])+',Ray')
