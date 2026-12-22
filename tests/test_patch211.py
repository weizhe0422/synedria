import sqlite3, unittest, subprocess
from unittest.mock import patch
import test_release, knowledge, studio, public_api, engine, kairos046 as k

class Patch(unittest.TestCase):
    setUp=test_release.Live.setUp
    setUpBase=test_release.Live.setUpBase
    command=test_release.Live.command
    start=test_release.Live.start
    draft=test_release.Live.draft
    runjob=test_release.Live.runjob
    def send(self,text,**opts):
        return studio.api(self.db,self.u,True,dict(op='command',text=text,**opts))

    def test_other(self):
        root='原始議題'*120+'Oracle-END'
        self.ask.return_value='結論：'+'甲'*260+'完整句。\n|截斷表格|'
        sid=self.start('快議 @Claude,Codex '+root)
        self.runjob(sid)
        r=self.send('快議 @Claude,Grok 請核對 M4',parent=sid,language='en',memory_budget='none')
        self.assertIn(root,r['text'])
        self.assertIn('完整句。',r['text'])
        self.assertNotIn('截斷表格',r['text'])
        child=self.send(r['quickReply']['items'][0]['action']['data'][4:])['text'].split()[-1]
        self.runjob(child)
        info=self.ask.call_args.args[1]
        self.assertIn(root,info['topic'])
        self.assertIn('完整句。',info['topic'])
        self.assertEqual(info['memory'],[])
        self.assertEqual(info['output_language'],'en')

    def test_unknown_parent(self):
        self.assertNotIn('quickReply',self.send('快議 @Claude,Codex test',parent='f'*16))

    def test_api_length(self):
        x=dict(op='draft',topic='s'*8000,mode='quick',agents=['Claude','Codex'],request_id='longtopic')
        r=public_api.dispatch(self.db,self.u,True,x)
        self.assertIn(x['topic'],r['text'])
        self.assertIn('輸出：en',r['text'])
        with self.assertRaises(ValueError):
            public_api.dispatch(self.db,self.u,True,dict(x,topic='x'*8001,request_id='overlimit'))

    def test_line_limit(self):
        self.assertIn('quickReply',self.command('快議 '+ 'A'*1200))
        with self.assertRaises(ValueError):self.command('快議 '+ 'A'*1201)

    def test_bad_options(self):
        for opts in [dict(language='unknown'),dict(memory_budget='all')]:
            with self.assertRaises(ValueError):self.send('快議 test',**opts)

class Rules(unittest.TestCase):
    def test_memories(self):
        with sqlite3.connect(':memory:') as c:
            c.execute('create table memories(id,fact_key,content,origin,source_ref,project,scope,status,valid_until)')
            for i in range(16):
                c.execute("insert into memories values(?,?,?,'agent_inferred',1,?,'project',?,?)",(i,'incident.'+str(i),'字'*600,'B' if i==13 else 'A','candidate' if i==14 else 'approved','2000-01-01' if i==15 else None))
            for budget,count in [('none',0),('standard',2),('expanded',12)]:
                rows=knowledge.select(c,'A','incident',budget)
                self.assertEqual(len(rows),count)
                self.assertTrue(all(m['id']<=12 for m in rows))

    def test_language(self):
        for lang,rule in [('auto','in English'),('zh-TW','用繁體中文')]:
            history=dict(topic='Explain latency',memory=[],output_language=knowledge.language('Explain latency',lang))
            with patch.object(k.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'ok',b'')) as run:
                k.ask(dict(who='Codex',task='test',label='提案'),history,None,False)
                self.assertIn(rule,run.call_args.kwargs['input'].decode())
        self.assertEqual(knowledge.language('說明 SQL'),'zh-TW')

    def test_handoff(self):
        x=engine.handoff('root','sid','Conclusion: '+ 'z'*550+'\nNext step: '+ 'x'*100)
        self.assertIn('z'*550,x)
        self.assertNotIn('Next step:',x)

    def test_loopback(self):
        import runtime,roster
        with patch.object(runtime,'local_only',True),patch.object(runtime,'mode','live'):
            roster.local_guard(dict(adapter='chat',endpoint='http://127.0.0.1:8080/v1/chat/completions'))
            for p in [dict(adapter='plugin'),dict(adapter='Claude'),dict(adapter='chat',endpoint='https://example.org/chat/completions')]:
                with self.assertRaises(ValueError):roster.local_guard(p)

class Pilot(unittest.TestCase):
    def test_blind_packet(self):
        import tempfile,runpy,io,contextlib,csv
        from pathlib import Path
        module=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/incident_pilot.py'))
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)/'pilot'
            module['init'](d)
            for f in d.glob('I*/*.txt'):
                if f.name!='prompt.txt':f.write_text('Test response.')
            usage=d/'usage.csv'
            usage.write_text(usage.read_text().replace(',,,,',',100,0,0,mock'))
            with self.assertRaises(ValueError):module['blind'](d,99)
            module['blind'](d,100)
            self.assertFalse((d/'review'/'mapping.csv').exists())
            self.assertEqual(len(list((d/'review').glob('I*.txt'))),5)
            marks=d/'review'/'scores.csv'
            with self.assertRaises(ValueError):module['score'](d)
            marks.write_text(marks.read_text().replace(',,,,,',',1,1,1,1,fixture'))
            with contextlib.redirect_stdout(io.StringIO()) as output:module['score'](d)
            self.assertIn('total 20 20 20',output.getvalue())
