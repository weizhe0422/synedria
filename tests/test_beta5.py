import base64,json,unittest,time
from unittest.mock import patch
import insights, research, test_research, test_reliability, session, knowledge, kairos046 as k, engine, runtime

class Reports(unittest.TestCase):
    setUpBase=test_research.Research.setUpBase
    setUp=test_research.Research.setUp
    api=test_research.Research.api
    runjob=test_research.Research.runjob
    search=test_research.Research.search

    def meeting(self):
        x=self.search()
        self.ask.return_value='[R1]「database engine」'
        draft=self.api('command',text='圓桌 @Claude,Codex,Grok SQLite',research_ids=[x['ticket']])
        sid=self.api('command',text=draft['quickReply']['items'][0]['action']['data'][4:])['text'].split()[-1]
        self.runjob(sid)
        return sid

    def test_file(self):
        q='owner/repo/src/main.py#L2-L4'
        self.http.return_value=dict(type='file',encoding='base64',path='src/main.py',
            html_url='https://github.com/owner/repo/blob/main/src/main.py',
            content=base64.b64encode(b'ignored\nif ok:\n    return 12\n# next\nend').decode())
        row=self.api('research',tool='file',query=q,consent=True)[0]
        self.assertEqual(row['excerpt'],'if ok:\n    return 12\n# next')
        self.assertTrue(row['url'].endswith('#L2-L4'))
        for path in ('a/b/../x','https://evil.com','a/b/.env','a/b#L1-L301','a/b?query'):
            with self.assertRaises(ValueError):research.file_query(path)
        self.http.return_value.update(type='symlink')
        with self.assertRaises(ValueError):self.api('research',tool='file',query=q,consent=True)

    def test_ledger(self):
        sid=self.meeting()
        r=self.api('report5',id=sid)
        self.assertEqual(len(r['groups']),3)
        self.assertTrue(r['turns'][-1]['citations'][0]['matched'])
        args=dict(kind='claim',id=sid,claim='Includes audit log',quote='database engine',source='R1',note='Summary only',verdict='不足',revision=0)
        for bad in (dict(quote='invented quote'),dict(source='R9'),dict(verdict='ok')):
            with self.assertRaises(ValueError):self.api('record5',**{**args,**bad})
        self.api('record5',**args)
        with self.assertRaises(ValueError):self.api('record5',**args)
        with self.assertRaises(ValueError):insights.packet(self.db,engine.P,'not-owner',sid)
        self.api('record5',id=sid,revision=1,kind='change',step=4,note='added a counterexample')
        self.assertEqual(len(self.api('report5',id=sid)['entries']),2)
        self.api('decision',id=sid,version=0,**{f:'SQLite' if i<3 else '' for i,f in enumerate(session.FIELDS[1:])})
        mid=self.db.execute("select id from memories where fact_key=?",('decision.'+sid,)).fetchone()[0]
        x=dict(id=sid,revision=2,kind='outcome',memory=mid,note='observed',verdict='符合')
        with self.assertRaises(ValueError):self.api('record5',**x)
        k.review(self.db,engine.P,mid,'approve',True)
        self.api('record5',**x)
        k.review(self.db,engine.P,mid,'revoke',True)
        with self.assertRaises(ValueError):self.api('record5',**dict(x,revision=3))
        self.assertEqual(self.api('report5',id=sid)['entries'][-1]['memory'],mid)

    def test_restore_and_integrity(self):
        read=lambda:knowledge.select(self.db,engine.P,'M4')
        self.assertTrue(read())
        marker=k.DB/'restore-notice.json'
        marker.write_text('{"created":123}')
        self.assertFalse(read())
        with self.assertRaises(ValueError):self.api('accept_restore',notice={},confirmed=True)
        self.api('accept_restore',notice={'created':123},confirmed=True)
        self.assertTrue(read())
        self.db.execute("drop index active_fact")
        self.assertFalse(read())
        self.assertFalse(insights.safety(self.db)['ok'])

class Health(unittest.TestCase):
    setUpBase=test_reliability.Recovery.setUpBase
    setUp=test_reliability.Recovery.setUp
    api=test_reliability.Recovery.api
    runjob=test_reliability.Recovery.runjob
    fail=test_reliability.Recovery.fail
    def test_rel001(self):
        x=self.fail()
        self.assertEqual(len([r for r in self.api('inspect_job',id=x['id'])['seats'] if r.get('state') in ('saved','recorded')]),7)
        self.api('resolve_seat',action='skip',**x)
        self.runjob(x['id'])
        v=self.api('report5',id=x['id'])
        self.assertTrue(v['turns'][7]['skipped'])
        self.assertIn('降級',v['status'])
        self.assertEqual(self.ask.call_count,1)
        self.assertEqual(self.api('state')['health']['Grok']['failures'],1)
    def test_cooldown(self):
        self.fail(category='quota')
        self.assertGreater(self.api('state')['health']['Grok']['wait'],0)
        text='快議 @Grok,Codex test'
        self.assertIn('15 分鐘',self.api('command',text=text)['text'])
        with patch.object(insights.time,'time',return_value=time.time()+910):
            self.assertEqual(self.api('state')['health']['Grok']['wait'],0)
