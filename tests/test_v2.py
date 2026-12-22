import http.client,contextlib,threading,unittest,tempfile,subprocess,json,sys,time,os,socket,shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import extension

class Community(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'community'
        self.env=dict(os.environ,KAIROS_HOME=str(self.root),HOME=tmp.name)
        self.env.pop('KAIROS_CONTAINER',None)
        self.cli('init','--project','Lab')
    def cli(self,*args,stdin=None):
        return subprocess.run([sys.executable,'-B','app/main.py',*args],input=stdin,env=self.env,text=True,capture_output=True,check=True).stdout.strip()
    def start(self,*args):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            self.port=sock.getsockname()[1]
        p=subprocess.Popen([sys.executable,'-B','app/main.py','serve','--port',str(self.port),*args],env=self.env,stdout=subprocess.DEVNULL)
        def stop():
            if p.poll() is None:p.terminate();p.wait(timeout=6)
        self.addCleanup(stop)
        self.token=self.cli('token')
        for i in range(80):
            try:return self.api('state')
            except OSError:time.sleep(.05)
        self.fail('Studio timeout')
    def api(self,op,**kw):
        with contextlib.closing(http.client.HTTPConnection('127.0.0.1',self.port,timeout=4)) as h:
            h.request('POST','/api/v2',json.dumps(dict(op=op,**kw)),{'Content-Type':'application/json','Authorization':'Bearer '+self.token})
            r=h.getresponse()
            data=json.loads(r.read())
            self.assertEqual(r.status,200,data)
            return data
    def meeting(self,mode,agents=None):
        rid=os.urandom(8).hex()
        args=dict(request_id=rid,mode=mode,agents=agents or ['Claude','Codex','Gemini','Grok'],topic='Oracle SQL')
        result=self.api('draft',**args)
        self.assertTrue(self.api('draft',**args)['duplicate'])
        sid=self.api('confirm',request_id=rid+'x',code=result['code'])['id']
        for _ in range(80):
            job=self.api('state')['jobs'][0]
            if job['state'] in ('unknown','done'):break
            time.sleep(.05)
        self.assertEqual(job['state'],'done',job)
        return sid
    def test_five_modes(self):
        state=self.start()
        self.assertEqual(state['project'],'Lab')
        self.assertFalse(state['environment']['openab'])
        for mode,n in [('quick',5),('debate',4),('roundtable',9),('blind',9),('team',5)]:
            with self.subTest(mode=mode):
                sid=self.meeting(mode)
                rows=self.api('read',id=sid)
                self.assertEqual(len(rows),n+1)
                self.assertIn('示範',rows[-1]['text'])
                self.assertTrue(all(self.api('audit',id=sid)['checks'].values()))
    def test_restore(self):
        self.start()
        sid=self.meeting('quick')
        dest=self.cli('snapshot').splitlines()[-1]
        self.env['KAIROS_HOME']=str(self.root.parent/'restored')
        self.cli('restore',dest,'--project','Lab',stdin='RESTORE\n')
        self.assertIn('1 場',self.cli('status'))
        self.assertIn(sid,self.cli('report',sid))
        with self.assertRaises(subprocess.CalledProcessError):self.cli('restore',dest,'--project','Lab',stdin='RESTORE\n')
    def test_kb(self):
        doc=self.root/'test.txt'
        doc.write_text('Oracle data consistency')
        self.cli('ingest',str(doc))
        self.assertEqual(self.cli('search','Oracle'),'[]')
        state=self.start()
        self.assertEqual(state['memories'][0]['status'],'candidate')
    def test_citation(self):
        rows=[None,(1,'A','[M4]「abcdefgh」 [M7]「abcdefgh」',1)]
        self.assertEqual([x['matched'] for x in extension.verify(rows,[dict(id=4,content='abcdefghij')])],[True,False])
    def test_provider(self):
        calls=[]
        class Mock(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                self.send_response(200);self.end_headers()
                self.wfile.write(json.dumps({'choices':[{'message':{'content':'Mock response'}}]}).encode())
        server=ThreadingHTTPServer(('127.0.0.1',0),Mock)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        p=self.root/'private/plugins'
        p.mkdir(parents=True)
        shutil.copyfile('examples/echo.py',p/'echo.py')
        for n,opts in [('Mock',['--adapter','chat','--model','mock','--endpoint',f'http://127.0.0.1:{server.server_port}/v1/chat/completions']),('Echo',['--adapter','plugin','--model','echo'])]:
            self.cli('agent','add',n,'--line','on','--role','Tester','--personality','Calm',*opts)
        (self.root/'skills').mkdir()
        (self.root/'skills/Mock.txt').write_text('Consider edge cases')
        self.start('--live')
        sid=self.meeting('quick',['Mock','Echo'])
        self.assertEqual(len(calls),2)
        self.assertIn('Consider edge cases',calls[0]['messages'][0]['content'])
        self.assertIn('Local plugin example',self.api('read',id=sid)[2]['text'])
    def test_approved_index(self):
        note=self.root/'note.txt'
        note.write_text('Oracle statement read consistency. 讀取一致性')
        self.cli('ingest',str(note))
        self.cli('ingest',str(note))
        state=self.start()
        self.assertEqual(len(state['memories']),1)
        m=state['memories'][0]
        with contextlib.closing(http.client.HTTPConnection('127.0.0.1',self.port)) as h:
            h.request('POST','/api',json.dumps(dict(op='review',action='approve',**m)),{'Content-Type':'application/json','Authorization':'Bearer '+self.token})
            r=h.getresponse()
            self.assertEqual(r.status,200,r.read())
        self.assertEqual(self.api('search',query='讀取')[0]['id'],m['id'])
        self.assertEqual(self.api('search',query='Oracle')[0]['content'],note.read_text())
        draft=self.api('draft',topic='Oracle',mode='quick',agents=['Claude','Codex'],request_id='knowledge001')
        self.assertIn('讀取一致性',draft['text'])
    def test_sdk(self):
        from examples.sdk import Council
        self.start()
        client=Council(self.token,self.port)
        draft=client.draft('SDK trial',['Claude','Grok'])
        self.assertIn('示範',draft['text'])
        client.decide(draft['code'],approve=False,request_id='cancel-01')
        self.assertFalse(client.state()['jobs'])
    def test_demo_excludes_provider(self):
        self.cli('agent','add','Offline','--adapter','plugin','--model','missing','--role','Test','--personality','Test','--line','on')
        self.start()
        sid=self.meeting('quick',['Claude','Offline'])
        self.assertEqual(len(self.api('audit',id=sid)['metrics']),3)
