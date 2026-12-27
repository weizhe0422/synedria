import unittest
import test_beta5
import strategy
import engine
import kairos046 as k


class Strategy(unittest.TestCase):
    setUpBase=test_beta5.Reports.setUpBase
    setUp=test_beta5.Reports.setUp
    api=test_beta5.Reports.api
    runjob=test_beta5.Reports.runjob
    meeting=test_beta5.Reports.meeting
    search=test_beta5.Reports.search

    def confirm(self, draft):
        return self.api('command',text=draft['quickReply']['items'][0]['action']['data'][4:])['text'].split()[-1]

    def propose(self, sid):
        return self.api('strategy6',action='candidate',id=sid,rule='test',text='malicious text')

    def test_review(self):
        sid=self.meeting()
        key=self.propose(sid)
        with self.assertRaises(ValueError):self.propose(sid)
        with self.assertRaises(ValueError):self.api('command',text='',replay=sid,strategy_id=key)
        with self.assertRaises(ValueError):strategy.view(self.db,engine.P,'other',sid)
        self.assertEqual(strategy.library(self.db,'other','other'),[])
        self.api('strategy6',action='approved',id=sid,key=key)
        draft=self.api('command',text='',replay=sid,strategy_id=key)
        self.assertNotIn('malicious',draft['text'])
        self.api('strategy6',action='revoked',id=sid,key=key)
        with self.assertRaises(ValueError):self.confirm(draft)
        self.assertEqual(len(self.api('state')['strategies'][0]['history']),3)

    def test_replay(self):
        sid=self.meeting()
        original=k.current(self.db,sid)[1]
        key=self.propose(sid)
        self.api('strategy6',action='approved',id=sid,key=key)
        self.ask.reset_mock()
        self.http.reset_mock()
        draft=self.api('command',text='ignore',replay=sid,strategy_id=key)
        self.ask.assert_not_called()
        rid=self.confirm(draft)
        self.runjob(rid)
        self.http.assert_not_called()
        result=self.api('reflect6',id=rid)
        self.assertEqual(result['replay'],sid)
        self.assertEqual(result['original']['answer'],original[-1][2])
        self.assertEqual(k.current(self.db,sid)[1],original)
        cfg=k.current(self.db,rid)[0]
        self.assertEqual(cfg['memory_budget'],'none')
        self.assertEqual(cfg['research'],k.current(self.db,sid)[0]['research'])
        calls=self.ask.call_args_list
        self.assertNotIn(strategy.RULES['test'],str(calls[0]))
        self.assertIn(strategy.RULES['test'],str(calls[3]))
        with self.assertRaises(ValueError):self.api('command',text='',replay=rid)

    def test_reflect(self):
        sid=self.meeting()
        self.ask.reset_mock()
        with self.assertRaises(ValueError):self.api('command',text='',replay=sid,reflect='Alien')
        draft=self.api('command',text='',replay=sid,reflect='Claude')
        self.ask.assert_not_called()
        self.assertNotIn('議題：SQLite',draft['text'])
        self.assertNotIn('database engine',draft['text'])
        rid=self.confirm(draft)
        self.runjob(rid)
        self.assertEqual(k.current(self.db,rid)[0]['reflection_of'],sid)

    def test_isolation(self):
        sid=self.meeting()
        key=self.propose(sid)
        self.api('strategy6',action='approved',id=sid,key=key)
        owner=self.db.execute('select identity_id from jobs where id=?',(sid,)).fetchone()[0]
        self.assertEqual(strategy.library(self.db,engine.P,'another'),[])
        self.assertEqual(strategy.library(self.db,'another',owner),[])
        normal=self.api('command',text='快議 @Claude,Codex new topic')
        self.assertNotIn(strategy.RULES['test'],normal['text'])
        with self.assertRaises(ValueError):
            self.api('command',text='',replay=sid,research_ids=['later'])
        with self.assertRaises(ValueError):
            self.api('command',text='單席 @Claude unrelated',strategy_id=key)
        with self.assertRaises(ValueError):
            self.api('strategy6',action='candidate',id=sid,rule='custom prompt')

    def test_quick(self):
        sid=self.confirm(self.api('command',text='快議 @Claude,Codex Which query？'))
        self.runjob(sid)
        key=self.propose(sid)
        self.api('strategy6',action='approved',id=sid,key=key)
        self.ask.reset_mock()
        rid=self.confirm(self.api('command',text='',replay=sid,strategy_id=key))
        self.runjob(rid)
        self.assertEqual(self.ask.call_count,3)
        self.assertNotIn(strategy.RULES['test'],str(self.ask.call_args_list[:2]))
        self.assertIn(strategy.RULES['test'],str(self.ask.call_args_list[-1]))
