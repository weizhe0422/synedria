import unittest,json,io,contextlib
from unittest.mock import patch
import test_agents as base, kairos046 as k, roster as r, legacy_fixture as line, council as co

class Protocols(unittest.TestCase):
    setUp=base.AgentTest.setUp
    cli=base.AgentTest.cli
    def test_quick(self):
        with patch.object(k,'ask',return_value='ok') as ask:
            self.cli('start','問題','--style','quick')
            self.assertEqual([len(v.args[1]['discussion']) for v in ask.call_args_list],[1,1,1,1,5])
            self.assertEqual(len(self.msg),6)
            self.assertEqual(self.msg[-1]['from'],'Claude')
    def test_blind(self):
        with patch.object(k,'ask',side_effect=[f'{n} 方案{i}' for i,n in enumerate(r.DEFAULT.split(','))]+['評']*4+['定案']) as ask:
            self.cli('start','題目','--style','blind')
            self.assertEqual(ask.call_count,9)
            cfg=json.loads(self.db.execute('select spec from runs').fetchone()[0])
            for i,op in enumerate(ask.call_args_list[4:8]):
                items=op.args[1]['discussion'][1:]
                self.assertEqual(len(items),3)
                self.assertNotIn('方案'+str(i),str(items))
                for name in cfg['roster']:self.assertNotIn(name,str(items))
                self.assertNotIn('方案'+cfg['labels'][op.args[0]['who']],dict(items))
            self.assertEqual(len(ask.call_args_list[-1].args[1]['discussion']),9)
            self.assertEqual([x['from'] for x in self.msg[1:5]],r.DEFAULT.split(','))
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.cli('audit')
            self.assertIn('9 / 9',out.getvalue())
            self.assertIn('方案A',out.getvalue())
            self.assertNotIn('題目',out.getvalue())
    def test_same_adapter(self):
        self.assertRaisesRegex(ValueError,'不同後端',co.prepare,r.compile_plan('roundtable','Claude,Grok,Ray'),'blind')
    def test_two_seats(self):
        self.assertRaises(ValueError,co.prepare,r.compile_plan('roundtable','Claude,Codex'),'blind')
    def test_follow_new(self):
        with patch.object(k,'ask',return_value='ok') as ask:
            self.cli('start','舊題','--members','Claude,Ray','--style','quick')
            self.assertRaisesRegex(ValueError,'share-history',self.cli,'follow','新題','--members','Claude,Gemini')
            self.assertEqual(ask.call_count,3)
            self.cli('follow','新題','--members','Claude,Gemini','--share-history')
            self.assertEqual(ask.call_count,8)
    def test_follow_endpoint(self):
        a=r.compile_plan('roundtable','Claude,Gemini')
        r.manage(['edit','Gemini','--model','gemini-foo'])
        b=r.compile_plan('roundtable','Claude,Gemini')
        self.assertRaises(ValueError,co.follow_check,a,b,False)
    def test_result_unknown(self):
        with patch.object(k,'ask',side_effect=TimeoutError()) as ask:
            self.assertRaises(TimeoutError,self.cli,'start','題目','--style','quick')
            self.assertRaisesRegex(ValueError,'retry-unknown',self.cli,'resume')
            self.assertEqual(ask.call_count,1)
        with patch.object(k,'ask',return_value='ok') as ask:
            self.cli('resume','--retry-unknown')
            self.assertEqual(ask.call_count,5)
        cfg=json.loads(self.db.execute('select spec from runs').fetchone()[0])
        self.assertEqual(cfg['trace']['0']['attempts'],2)
    def test_staged_restore(self):
        self.db.execute("""create trigger fail_agent before insert on lab_v1 when NEW.who='Claude' begin select raise(abort,'inject'); end""")
        with patch.object(k,'ask',return_value='已保存') as ask:
            self.assertRaisesRegex(Exception,'inject',self.cli,'start','題目','--style','quick')
            self.assertEqual(ask.call_count,1)
            self.db.execute('drop trigger fail_agent')
            self.cli('backup')
            self.cli('resume')
            self.assertEqual(ask.call_count,5)
            self.assertEqual(self.msg[1]['body'],'已保存')
    def test_line_quick(self):
        a=line.Chair(False,None)
        self.assertIn('5 次',a.command('快議 主題'))
        self.assertIn('9 次',a.command('盲評 主題'))
        self.assertNotIn('確認 ',a.command('盲評 @Claude,Codex 主題'))
        self.assertIsNone(a.draft)
    def test_line_blind_live_stub(self):
        a=line.Chair(True,lambda _:None)
        with patch.object(k,'ask',return_value='回覆') as ask:
            self.assertIn('7 次',a.command('盲評 @Claude,Codex,Grok 測試'))
            a.command('確認 '+a.draft[0])
            a.thread.join()
            self.assertIn('7/7',a.state)
            self.assertEqual([len(c.args[1]['discussion']) for c in ask.call_args_list],[1,1,1,3,3,3,7])
    def test_team_contract(self):
        a=co.prepare(r.compile_plan('team'))
        self.assertIn('排除範圍',a['steps'][0]['task'])
        self.assertIn('證據',a['steps'][-2]['task'])
