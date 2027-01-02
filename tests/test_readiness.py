"""Release gate: synthetic jobs, no network or secrets."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import engine as e
import kairos046 as k
import manager
import runtime
import reliability
import test_strategy
import vault


class Gate(unittest.TestCase):
    setUpBase = test_strategy.Strategy.setUpBase
    api = test_strategy.Strategy.api
    meeting = test_strategy.Strategy.meeting
    propose = test_strategy.Strategy.propose
    confirm = test_strategy.Strategy.confirm
    search = test_strategy.Strategy.search
    runjob = test_strategy.Strategy.runjob

    def setUp(self):
        test_strategy.Strategy.setUp(self)
        for key in ('room','notify'):
            self.enterContext(patch.object(runtime,key,False))
        (k.ROOT/'project').write_text(e.P)
        self.enterContext(patch.object(e,'local_uid',self.u,create=True))

    def cli(self,*args,ok=True):
        proc = subprocess.run(['./synedria',*args],text=True,capture_output=True,input='RESTORE\n',
                              env=dict(os.environ,SYNEDRIA_HOME=str(k.ROOT)))
        self.assertEqual(proc.returncode==0,ok,proc.stderr)
        return proc.stdout+proc.stderr

    def closed(self, sid, state):
        v=self.api('inspect_job',id=sid)
        self.assertEqual(v['state'],state)
        req=dict(id=sid,revision=v['revision'],confirm=True)
        for overrides in (dict(revision='old'),dict(confirm=False)):
            with self.assertRaises(ValueError):
                self.api('close_job',**{**req,**overrides})
        self.api('close_job',**req)
        with self.assertRaises(ValueError):self.api('close_job',**req)
        after=self.api('inspect_job',id=sid)
        self.assertEqual(after['state'],'cancelled')
        self.assertEqual(after['closure']['previous'],state)
        self.assertEqual(v['seats'],after['seats'])
        self.assertIsNone(e.claim(self.db,self.u))

    def test_revoked_replay(self):
        sid=self.meeting()
        key=self.propose(sid)
        self.api('strategy6',id=sid,key=key,action='approved')
        rid=self.confirm(self.api('command',text='',replay=sid,strategy_id=key))
        self.api('strategy6',id=sid,key=key,action='revoked')
        self.ask.reset_mock()
        self.assertEqual(e.claim(self.db,self.u),rid)
        self.assertFalse(e.execute(self.db,self.u,rid))
        self.assertEqual(self.api('inspect_job',id=rid)['state'],'blocked')
        self.assertEqual(self.api('state')['jobs'][0]['state'],'blocked')
        with self.assertRaises(ValueError):manager.recover(rid)
        self.ask.assert_not_called()
        with self.assertRaises(ValueError):vault.snapshot()
        self.closed(rid,'blocked')
        src=vault.snapshot()
        self.assertIn('REHEARSAL PASS',self.cli('drill',str(src)))
        with patch.dict(os.environ,SYNEDRIA_HOME=str(k.ROOT/'other')):
            p=subprocess.run(['./synedria','restore',str(src)],input='RESTORE\n',capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.api('state')['strategies'][0]['state'],'revoked')

    def test_unknown(self):
        rid=self.confirm(self.api('command',text='快議 @Claude,Codex Database'))
        self.ask.side_effect=TimeoutError('sensitive')
        self.assertEqual(e.claim(self.db,self.u),rid)
        with self.assertRaises(ValueError):
            self.api('close_job',id=rid,revision=self.api('inspect_job',id=rid)['revision'],confirm=True)
        self.assertFalse(e.execute(self.db,self.u,rid))
        v=self.api('inspect_job',id=rid)
        self.assertNotIn('sensitive',str(v))
        self.assertEqual(v['seats'][0]['diagnostic']['category'],'timeout')
        self.closed(rid,'unknown')

    def test_drill_legacy_unresolved(self):
        sid=self.meeting()
        self.db.execute("update jobs set state='unknown' where id=?",(sid,))
        self.db.commit()
        with patch.object(vault,'ready'),patch.object(vault,'rehearse'):
            src=vault.snapshot()
        with self.assertRaises(ValueError):vault.restore(src)
        self.cli('drill',str(src),ok=False)

    def test_notification_pending(self):
        sid=self.meeting()
        with self.db:
            self.db.execute("insert into outbox(job,identity_id,message,state) select id,identity_id,'{}','pending' from jobs where id=?",(sid,))
        with self.assertRaises(ValueError):vault.snapshot()

    def test_failed_drill_preserves_good_snapshot(self):
        good=vault.snapshot(True)
        with patch.object(vault,'rehearse',side_effect=ValueError('injected')):
            with self.assertRaises(ValueError):vault.snapshot(True)
        self.assertEqual(vault.latest(),[good])

    def test_grade_replay_once(self):
        sid=self.meeting()
        key=self.propose(sid)
        self.api('strategy6',action='approved',id=sid,key=key)
        rid=self.confirm(self.api('command',text='',replay=sid,strategy_id=key))
        self.runjob(rid)
        r=self.api('reflect6',id=rid)
        self.assertIn('strategy',r['changes'])
        self.assertIsNone(r['metering']['usd'])
        for target,note in ((sid,'original'),(rid,''),(rid,'password=xyz')):
            with self.assertRaises(ValueError):self.api('grade7',id=target,rating='better',note=note)
        self.api('grade7',id=rid,rating='tie',note='Same observations')
        with self.assertRaises(ValueError):self.api('grade7',id=rid,rating='better',note='double')
        counts=self.api('state')['strategies'][0]['ratings']
        self.assertEqual((counts['tie'],counts['n']),(1,1))
        self.assertEqual(self.api('reflect6',id=rid)['grade']['rating'],'tie')

    def test_usage_by_attempt(self):
        import observatory as o
        import fleet
        def sample():
            o.provider_counts(dict(usage=dict(input_tokens=40,output_tokens=10),total_cost_usd=0),True)
            return 'valid'
        self.assertEqual(fleet._run(sample)[2:4],([40,10],0))
        self.assertEqual(fleet._run(lambda:'hello')[2:4],(None,None))
        trace={'0':dict(attempts=2,previous=[dict(error='TimeoutError')],usage=[40,10],cost_usd=0)}
        self.assertEqual(o.metering(trace),dict(calls=2,tokens=50,token_reports=1,usd=0,cost_reports=1))

    def test_owner_drill(self):
        src=vault.snapshot()
        self.assertTrue(self.api('state')['backups'][0]['rehearsed'])
        self.assertEqual(self.api('drill7',name=src.name)['status'],'REHEARSAL PASS')
        with self.assertRaises(ValueError):self.api('drill7',name='../vault/'+src.name)

    def test_chair_is_free_during_rehearsal(self):
        import line046
        restore=vault.rehearse
        def check(*args):
            with line046.lock('.chair.lock'):return restore(*args)
        with patch.object(vault,'rehearse',side_effect=check):vault.snapshot(True)

    def test_close_queued_ownership(self):
        sid=self.confirm(self.api('command',text='快議 @Claude,Codex Synthetic'))
        v=self.api('inspect_job',id=sid)
        for project,owner in (('other',self.u),(e.P,'other')):
            with self.assertRaises(ValueError):
                reliability.close_job(self.db,project,owner,dict(id=sid,revision=v['revision'],confirm=True))
        self.closed(sid,'queued')
