import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import engine
import followup
import operations
import runtime
import test_incidents


class Reviews(unittest.TestCase):
    setUpBase = test_incidents.Cases.setUpBase
    setUp = test_incidents.Cases.setUp
    act = test_incidents.Cases.act

    def decide(self,**kw):
        return self.act('decision',**self.x,text='restricted',confirm=True,assumption='private',**kw)

    def feed(self):
        return followup.queue(self.db,engine.P,self.owner)

    def test_no_content_or_foreign_case(self):
        self.decide()
        self.assertEqual(self.feed()[0]['pending'],1)
        self.assertNotIn('private',str(self.feed()))
        self.assertNotIn('restricted',str(self.feed()))
        self.assertFalse(followup.queue(self.db,engine.P,self.owner+1))
        self.assertFalse(followup.queue(self.db,'another',self.owner))

    def test_ack_preserves_warning_and_reopens(self):
        d=self.decide(due='2020-01-01T00:00Z')
        self.assertEqual(self.feed()[0]['state'],'attention')
        a=self.act('ack',**d)
        self.assertTrue(self.feed()[0]['acknowledged'])
        with self.assertRaises(ValueError):self.act('ack',**d)
        with self.assertRaises(ValueError):self.act('ack',**a)
        self.act('outcome',**a,target='D3.1',verdict='排除',evidence=2,text='private')
        self.assertEqual(self.feed()[0]['warnings'],2)
        self.assertFalse(self.feed()[0]['acknowledged'])

    def test_upcoming(self):
        due=followup.datetime.now(followup.timezone.utc)+followup.timedelta(days=2)
        self.decide(due=due.isoformat())
        self.assertEqual(self.feed()[0]['state'],'upcoming')

    def test_invalidated_assumption(self):
        d=self.decide()
        self.act('outcome',**d,target='D3.1',verdict='排除',evidence=2,text='example')
        self.assertEqual(self.feed()[0]['warnings'],1)


class Operations(unittest.TestCase):
    def test_launch_profile(self):
        with patch.dict(os.environ,KAIROS_MUSE_KEY='sensitive'):
            p=operations.plist()
            self.assertNotIn('sensitive',str(p))
            self.assertNotIn('--live',p['ProgramArguments'])
            self.assertTrue(p['KeepAlive'])
        with patch.object(runtime,'local_only',True):
            with self.assertRaises(ValueError):operations.plist(True,True)

    def test_mcp(self):
        requests=[('initialize',{'protocolVersion':'2025-06-18'}),('notifications/initialized',{}),
                  ('tools/list',{}),('tools/call',{'name':'list_reviews'}),
                  ('tools/call',{'name':'read_decision','arguments':{'id':'a'*16}}),
                  ('tools/call',{'name':'list_reviews','arguments':{'owner':2}})]
        lines=[dict(jsonrpc='2.0',method=m,params=p,**({} if i==1 else {'id':i})) for i,(m,p) in enumerate(requests)]
        stdin=io.StringIO(''.join(json.dumps(x)+'\n' for x in lines))
        with patch('sys.stdin',stdin),contextlib.redirect_stdout(io.StringIO()) as out,patch.object(followup,'read',return_value=[]) as db:
            followup.serve('test',False)
        result=[json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual(len(result),5)
        self.assertEqual(result[0]['result']['protocolVersion'],'2025-06-18')
        self.assertEqual(len(result[1]['result']['tools']),1)
        db.assert_called_once_with('test')
        for r in result[-2:]:self.assertIn('error',r)

    def test_muse_request(self):
        from unittest.mock import MagicMock
        import roster
        p=dict(name='Muse',adapter='chat',role='research',personality='ask',model='muse-spark-1.3',
               endpoint=operations.META,enabled=False,line=True)
        conn=MagicMock()
        response=conn.getresponse.return_value
        response.status=200
        response.read.return_value=b'{"choices":[{"message":{"content":"SYNEDRIA_OK"}}]}'
        with patch.object(roster,'read',return_value={'Muse':p}),patch.object(runtime,'local_only',False), \
             patch.object(roster,'api_token',return_value='fixture'),patch('builtins.input',return_value='TEST'), \
             patch('http.client.HTTPSConnection',return_value=conn) as connect:
            operations.muse(['test'])
            self.assertEqual(connect.call_args.args[0],'api.meta.ai')
            self.assertEqual(conn.request.call_args.args[:2],('POST','/v1/chat/completions'))
            self.assertEqual(len(json.loads(conn.request.call_args.args[2])['messages']),1)
            response.status=429
            with self.assertRaises(ValueError):operations.muse(['test'])
            self.assertEqual(conn.request.call_count,2)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ,HOME=tmp,KAIROS_MUSE_KEY='example')
            def run(*args,ok=True):
                r=subprocess.run(['./synedria',*args],env=env,text=True,capture_output=True)
                self.assertEqual(r.returncode==0,ok,r.stderr)
                return r.stdout
            run('init')
            run('muse','add')
            run('muse','add',ok=False)
            run('muse','check')
            self.assertFalse(json.loads(run('agent','show','Muse'))['enabled'])
            env['SYNEDRIA_LOCAL_ONLY']='1'
            run('muse','test',ok=False)
            self.assertNotIn('example',run('service','preview'))
            run('upgrade-cases')
            self.assertEqual(json.loads(run('reviews')),[])
            run('health',ok=False)

    def test_auto_backup(self):
        try:import cryptography
        except ImportError:self.skipTest('Optional cryptography')
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ,HOME=tmp)
            dest=Path(tmp)/'copy'
            dest.mkdir()
            key=Path(tmp)/'pass'
            key.write_text('sample passphrase for fixture')
            def run(*args):
                return subprocess.run(['./synedria',*args],env=env,capture_output=True)
            self.assertEqual(run('init').returncode,0)
            key.chmod(0o644)
            self.assertNotEqual(run('backup-auto',dest,key).returncode,0)
            key.chmod(0o600)
            self.assertEqual(run('backup-auto',dest,key).returncode,0)
            self.assertTrue(next(dest.glob('*.syn')).read_bytes().startswith(b'SYN24'))
            dest.rename(Path(tmp)/'offline')
            self.assertFalse(json.loads(run('health').stdout)['latest_export_present'])
            self.assertEqual(run('backup-auto','off').returncode,0)
