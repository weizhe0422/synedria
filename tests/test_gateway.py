import unittest, sqlite3, dataclasses, test_core, contextlib, concurrent.futures
import kairos046 as k
import gateway040 as g

class Gateway(unittest.TestCase):
    switch=test_core.Test.switch
    cli=test_core.Test.cli
    def setUp(self):
        test_core.Test.setUp(self)
        self.cli('memory','add','backup.days','7')
        self.cli('memory','approve','M1',answer='APPROVE M1')
        self.c=c=sqlite3.connect(k.FILE)
        self.addCleanup(c.close)
        c.execute('pragma foreign_keys=on')
        self.sig=k.export(c)
        self.x=g.Command('line','U','e','K-7','test')
    def up(self):
        self.assertIn('UPGRADE 5 PASS',self.cli('upgrade5',answer='UPGRADE5'))
        self.back=str(sorted(k.OUT.glob('*.db'))[-1])
        self.assertEqual(k.digest(self.c,4),self.sig)
    def setup_ids(self):
        self.up()
        g.identity(self.c,'line','U',True)
        g.identity(self.c,'telegram','42',True)
    def test_no_write(self):
        self.assertIn('REHEARSE PASS',self.cli('rehearse'))
        self.assertEqual(k.export(self.c),self.sig)
        self.assertRaises(ValueError,self.cli,'upgrade5')
        self.assertEqual(self.c.execute('pragma user_version').fetchone(),(4,))
    def test_injected(self):
        def fail():raise ValueError('fault')
        self.assertRaisesRegex(ValueError,'fault',g.migrate,k,self.c,self.sig,fail)
        self.assertEqual(k.export(self.c),self.sig)
        self.up()
    def test_reversible(self):
        self.up()
        self.assertIn('已就緒',self.cli('upgrade5'))
        self.assertIn('ROLLBACK 4 PASS',self.cli('rollback4',self.back,answer='ROLLBACK4'))
        self.assertEqual(k.export(self.c),self.sig)
    def test_protect(self):
        self.setup_ids()
        self.assertRaises(ValueError,self.cli,'rollback4',self.back,answer='ROLLBACK4')
        g.check(self.c)
    def test_changed_history(self):
        self.up()
        self.cli('memory','add','backup.days','30')
        self.assertRaises(ValueError,self.cli,'rollback4',self.back,answer='ROLLBACK4')
    def test_restore_v5(self):
        self.setup_ids()
        g.receive(self.c,self.x)
        self.cli('backup')
        src=str(sorted(k.OUT.glob('*.db'))[-1])
        self.switch('restore')
        self.cli('restore',src,answer='RESTORE')
        self.assertIn('VERIFY PASS',self.cli('verify',src))
        self.assertIn(self.sid,self.cli('list'))
        rows=self.cli('memory','preview').splitlines()
        self.assertEqual({line.split()[0] for line in rows},{'Claude','Codex','Gemini','Grok'})
        for line in rows:
            m,=k.json.loads(line.split(' ',1)[1])
            self.assertEqual((m['id'],m['content'],m['reviewed_by']),(1,'7','owner'))
    def test_groups(self):
        self.assertRaises(ValueError,g.line_sim,{'source':{'type':'group'}})
        self.assertRaises(ValueError,g.telegram_sim,{'message':{'chat':{'type':'group'}}})
    def test_permissions(self):
        self.up()
        self.assertRaises(ValueError,g.receive,self.c,self.x)
        self.cli('identity','bind','line','U',answer='BIND')
        g.receive(self.c,self.x)
        self.cli('identity','revoke','line','U',answer='REVOKE')
        self.assertIsNone(g.claim(self.c))
        self.assertRaises(ValueError,g.receive,self.c,self.x)
    def test_replay(self):
        self.setup_ids()
        for i in range(100):g.receive(self.c,self.x)
        g.receive(self.c,dataclasses.replace(self.x,channel='telegram',uid='42'))
        self.assertEqual(self.c.execute('select count(*) from inbox').fetchone(),(2,))
        self.assertEqual(self.c.execute('select count(*) from jobs').fetchone(),(1,))
        self.assertRaises(ValueError,g.receive,self.c,dataclasses.replace(self.x,topic='changed'))
        self.assertRaises(ValueError,g.receive,self.c,dataclasses.replace(self.x,topic='changed',eid='x'))
        self.assertRaises(ValueError,g.status,self.c,'telegram','42','other','K-7')
    def test_race(self):
        self.setup_ids()
        def worker(i):
            with contextlib.closing(sqlite3.connect(k.FILE)) as c:
                g.receive(c,self.x)
                return g.claim(c)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(worker,range(12))).count('K-7'),1)
    def test_crash(self):
        self.setup_ids()
        g.receive(self.c,self.x)
        g.claim(self.c)
        g.recover(self.c)
        self.assertIsNone(g.claim(self.c))
        self.assertEqual(g.status(self.c,'line','U','AI-Lab','K-7'),'unknown')
        self.assertRaises(ValueError,g.finish,self.c,'K-7','late')
    def test_notification(self):
        self.setup_ids()
        g.receive(self.c,self.x)
        g.finish(self.c,g.claim(self.c),'done')
        g.notify(self.c,lambda *args:False)
        g.notify(self.c,lambda *args:True)
        g.notify(self.c,lambda *args:self.fail())
        self.assertEqual(self.c.execute('select attempts,state from outbox').fetchone(),(2,'sent'))
    def test_decision_race(self):
        from unittest.mock import patch
        import threading,sys,io
        self.up()
        self.cli('memory','add','backup.days','30')
        barrier=threading.Barrier(2)
        def confirm(msg):
            barrier.wait(timeout=5)
            return msg.split('輸入 ')[1].split(' >')[0]
        def worker(action):
            with contextlib.closing(sqlite3.connect(k.FILE)) as db:
                try:k.review(db,'AI-Lab',2,action)
                except ValueError as exc:
                    self.assertRegex(str(exc),'變動|衝突')
                    return False
                return True
        with contextlib.redirect_stdout(io.StringIO()),patch('builtins.input',side_effect=confirm),patch.object(sys.stdin,'isatty',return_value=True),concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(worker,['approve','reject'])),1)
        self.assertEqual(self.c.execute("select count(*) from events where memory_id=2 and action in ('approve','reject')").fetchone(),(1,))
        self.assertEqual(self.c.execute("select count(*) from memories where status='approved'").fetchone(),(1,))
