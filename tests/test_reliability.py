import unittest
from unittest.mock import patch
import test_fleet, runtime, reliability, engine as e, studio, kairos046 as k

class Recovery(unittest.TestCase):
    setUpBase=test_fleet.Fleet.setUpBase
    runjob=test_fleet.Fleet.runjob
    def setUp(self):
        test_fleet.Fleet.setUp(self)
        for key in ('room','notify'):self.enterContext(patch.object(runtime,key,False))
    def api(self,op,**kw):
        return studio.api(self.db,self.u,True,dict(op=op,**kw))
    def fail(self,legacy=False,category='cli_exit'):
        def reply(step,*args):
            if step['label']=='交叉評論' and step['who']=='Grok':
                raise reliability.ModelError('private stderr',category,1,109,0)
            return 'answer '+step['who']
        self.ask.side_effect=reply
        env=runtime.service()
        if legacy:env['version']='1.0.0-beta.4'
        with patch.object(runtime,'service',return_value=env):
            r=self.api('command',text='圓桌 @Claude,Codex,Gemini,Grok test')
            code=r['quickReply']['items'][0]['action']['data'][4:]
            sid=self.api('command',text=code)['text'].split()[-1]
            self.assertEqual(e.claim(self.db,self.u),sid)
            self.assertFalse(e.execute(self.db,self.u,sid))
            if legacy:
                with self.db:self.db.execute("update jobs set state='calling' where id=?",(sid,))
                self.assertFalse(e.execute(self.db,self.u,sid,True))
        v=self.api('inspect_job',id=sid)
        self.assertEqual(v['index'],7,v)
        self.assertNotIn('private stderr',str(v))
        self.assertEqual(v['seats'][7]['attempts'],1+legacy)
        self.assertIn('retry',v['choices'])
        self.ask.reset_mock()
        self.ask.side_effect=None
        self.ask.return_value='recovered'
        return dict(id=sid,revision=v['revision'],accept_cost=True)
    def test_retry(self):
        x=self.fail(True)
        self.api('resolve_seat',action='retry',**x)
        with self.assertRaises(ValueError):self.api('resolve_seat',action='retry',**x)
        self.runjob(x['id'])
        self.assertEqual(self.ask.call_count,2)
    def test_skip(self):
        x=self.fail()
        with self.assertRaises(ValueError):self.api('resolve_seat',action='skip',**dict(x,accept_cost=False))
        self.api('resolve_seat',action='skip',**x)
        self.runjob(x['id'])
        self.assertEqual(self.ask.call_count,1)
        self.assertTrue(self.api('inspect_job',id=x['id'])['seats'][7]['skipped'])
    def test_delegate(self):
        x=self.fail()
        with self.assertRaises(ValueError):self.api('resolve_seat',action='replace:Other',**x)
        self.api('resolve_seat',action='replace:Claude',**x)
        self.runjob(x['id'])
        self.assertEqual(k.current(self.db,x['id'])[1][8][1],'Claude')
