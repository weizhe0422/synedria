import sqlite3,unittest,json,contextlib,http.client,time
from unittest.mock import patch
import incidents as journal, test_release, test_v2, kairos046 as k, studio, runtime, extension,engine as e

class Cases(unittest.TestCase):
    setUpBase=test_release.Live.setUpBase
    runjob=test_release.Live.runjob
    def setUp(self):
        test_release.Live.setUp(self)
        self.base=k.export(self.db)
        journal.migrate(self.db,self.base)
        self.owner=k.gateway.owner(self.db,'line',self.u)
        self.x=self.act('new',text='Oracle SQL M4')
    def act(self,kind,**args):
        return studio.api(self.db,self.u,True,dict(op='case',kind=kind,**args))
    def test_append_only(self):
        self.assertEqual(k.digest(self.db,5),self.base)
        self.assertNotEqual(k.export(self.db),self.base)
        for sql in ['delete from incident_log',"update incident_log set payload='{}'"]:
            with self.assertRaises(sqlite3.IntegrityError),self.db:self.db.execute(sql)
        self.assertFalse(journal.records(self.db,'Other',self.owner,self.x['id']))
        self.assertFalse(journal.records(self.db,e.P,self.owner+1,self.x['id']))
    def test_times(self):
        with self.assertRaises(ValueError):
            self.act('evidence',**self.x,text='log',known='2024-01-02T09:00+08:00',occurred='2024-01-02T10:00+08:00')
        self.act('evidence',**self.x,text='log',known='2024-01-02T09:00+08:00',occurred='2024-01-02T08:00+08:00')
        self.assertTrue(self.act('read',**self.x)[-1]['known'].startswith('2024-01-02T01:00'))
    def test_conflict(self):
        self.act('hypothesis',**self.x,text='H1',test='measure')
        with self.assertRaises(ValueError):self.act('reuse',**self.x,answer='有')
    def test_versions(self):
        with self.assertRaises(ValueError):self.act('decision',**self.x,text='skip')
        y=self.act('decision',**self.x,confirm=True,text='one',prediction='p1\np2')
        z=self.act('decision',**y,confirm=True,text='two')
        self.assertEqual(self.act('read',**z)[-1]['supersedes'],3)
        self.act('outcome',**z,target='D3.2',evidence=2,text='observed',verdict='成立')
        self.assertEqual(k.digest(self.db,5),self.base)
    def test_no_decision(self):
        y=self.act('hypothesis',**self.x,text='IO',test='waits')
        with self.assertRaises(ValueError):self.act('outcome',**y,target='H9',evidence=2,text='unknown',verdict='無法判定')
        self.act('outcome',**y,target='H3',evidence=2,text='unknown',verdict='無法判定')
    def draft(self):
        return studio.api(self.db,self.u,True,dict(op='command',text='盲評 @Claude,Codex,Grok Oracle SQL M4',incident=dict(**self.x,evidence=2)))
    def test_external_denied(self):
        with self.assertRaises(ValueError):self.draft()
    def test_stages(self):
        with patch.object(runtime,'mode','demo'),patch.object(runtime,'room',False),patch.object(runtime,'notify',False),patch.object(extension,'simulate',wraps=extension.simulate) as model,patch('engine.time.sleep'):
            r=self.draft()
            code=r['quickReply']['items'][0]['action']['data'][4:]
            sid=studio.api(self.db,self.u,True,dict(op='command',text=code))['text'].split()[-1]
            self.runjob(sid)
            prompts=[a.args[2] for a in model.call_args_list]
            self.assertEqual(len(prompts),7)
            self.assertEqual(prompts[:3],[prompts[0]]*3)
            self.assertEqual(prompts[0]['memory'],[])
            self.assertNotIn('team',prompts[0])
            self.assertEqual(prompts[3]['memory'][0]['id'],4)
            self.assertEqual(self.act('read',**self.x)[-1]['text'],sid)

class Upgrade(unittest.TestCase):
    setUp=test_v2.Community.setUp
    cli=test_v2.Community.cli
    def test_upgrade(self):
        self.assertIn('Schema 6 ready',self.cli('upgrade-cases'))
        self.assertIn('already enabled',self.cli('upgrade-cases'))
        out=self.cli('snapshot').splitlines()[-1]
        self.assertIn("'schema': 6",self.cli('drill',out))

    start=test_v2.Community.start
    api=test_v2.Community.api
    def post(self,op,**args):
        with contextlib.closing(http.client.HTTPConnection('127.0.0.1',self.port,timeout=5)) as h:
            h.request('POST','/api',json.dumps(dict(op=op,**args)),{'Content-Type':'application/json','Authorization':'Bearer '+self.token})
            response=h.getresponse()
            result=json.loads(response.read())
            self.assertEqual(response.status,200,result)
            return result

    def test_studio_demo(self):
        self.cli('upgrade-cases')
        self.assertEqual(self.start()['schema'],6)
        new=self.post('case',kind='new',text='Oracle SQL 3s to 900s')
        self.assertEqual(self.post('case',kind='list')[0]['title'],'Oracle SQL 3s to 900s')
        data=self.post('case',kind='hypothesis',text='plan',test='measure',**new)
        r=self.post('command',text='盲評 @Claude,Codex,Grok Oracle SQL 3s to 900s',incident=dict(**data,evidence=2),memory_budget='none')
        code=r['quickReply']['items'][0]['action']['data'][4:]
        sid=self.post('command',text=code)['text'].split()[-1]
        for _ in range(90):
            job=self.api('state')['jobs'][0]
            if job['state'] in ('unknown','done'):break
            time.sleep(.25)
        self.assertEqual(job['state'],'done')
        self.assertEqual(self.post('case',kind='read',**data)[-1]['text'],sid)
        self.assertNotIn('Oracle',self.post('command',text='報告 '+sid)['text'])
        out=self.post('case',kind='outcome',id=new['id'],rev=4,text='No plan available',target='H3',verdict='無法判定',evidence=2)
        self.assertEqual(out['rev'],5)
        self.assertEqual(len(self.post('read',id=sid)),8)

    def test_nonempty_restore(self):
        import os
        self.cli('upgrade-cases')
        with contextlib.closing(sqlite3.connect(self.root/'database'/'kairos.db')) as c:
            owner=c.execute('select id from identities').fetchone()[0]
            case=journal.api(c,'Lab',owner,dict(kind='new',text='Synthetic only'))
            before=k.verify(c)
        out=self.cli('snapshot').splitlines()[-1]
        self.env['KAIROS_HOME']=str(self.root.parent/'recovered')
        self.cli('restore',out,'--project','Lab',stdin='RESTORE\n')
        with contextlib.closing(sqlite3.connect(self.root.parent/'recovered'/'database'/'kairos.db')) as c:
            self.assertEqual(k.verify(c),before)
            self.assertEqual(journal.records(c,'Lab',owner,case['id'])[-1]['text'],'Synthetic only')

    def test_rollback(self):
        with contextlib.closing(sqlite3.connect(self.root/'database'/'kairos.db')) as c:
            before=k.verify(c)
            with patch.object(journal,'check',side_effect=ValueError('fault')),self.assertRaises(ValueError):
                journal.migrate(c,before)
            self.assertEqual(c.execute('pragma user_version').fetchone()[0],5)
            self.assertFalse(c.execute("select 1 from sqlite_master where name='incident_log'").fetchone())
            self.assertEqual(k.verify(c),before)

class Release(unittest.TestCase):
    setUpBase=Cases.setUpBase
    setUp=Cases.setUp
    act=Cases.act
    def test_capture_gate(self):
        first=self.act('read',**self.x)[-1]
        y=self.act('evidence',**self.x,text='late',known='2000-01-01T00:00Z',filename='slow.log')
        z=self.act('decision',**y,confirm=True,text='answer')
        r=self.act('replay',**z,cutoff=first['time'])
        self.assertEqual(r['refs'],[2])
        self.assertNotIn('late',r['text'])
        self.assertNotIn('answer',self.act('replay',**z,cutoff=journal.now())['text'])

    def test_stable_ids(self):
        y=self.act('decision',**self.x,confirm=True,text='one',prediction='a\nb')
        z=self.act('decision',**y,confirm=True,text='two',prediction='b\nc')
        entry=self.act('read',**z)[-1]
        self.assertEqual([i['id'] for i in entry['items']],['D3.2','D4.2'])
        self.assertEqual(entry['retired'],['D3.1'])
        self.act('outcome',**z,target='D3.2',evidence=2,verdict='成立',text='yes')
        self.assertEqual(self.act('read',**z)[-1]['decision_revision'],4)

    def test_import(self):
        import hashlib
        for bad in ('../query.log','sample.exe','a/b.sql'):
            with self.assertRaises(ValueError):self.act('evidence',**self.x,text='x',filename=bad)
        y=self.act('evidence',**self.x,text='x\r\ny',filename='query.sql')
        self.assertEqual(self.act('read',**y)[-1]['sha256'],hashlib.sha256(b'x\ny').hexdigest())

    def test_replay_guard(self):
        cutoff=journal.now()
        cmd='盲評 @Claude,Codex,Grok [Evidence #2]\nOracle SQL M4'
        with patch.object(runtime,'mode','demo'):
            def draft(text,level):
                return studio.api(self.db,self.u,True,dict(op='command',text=text,incident=dict(**self.x,cutoff=cutoff),memory_budget=level))
            with self.assertRaises(ValueError):draft(cmd,'standard')
            with self.assertRaises(ValueError):draft(cmd+' later','none')
            self.assertIn('quickReply',draft(cmd,'none'))
