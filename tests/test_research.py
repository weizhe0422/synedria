import json, os, unittest
from unittest.mock import patch, MagicMock
import research as r, runtime, studio, test_release, kairos046 as k, engine as e

sample={'query':{'search':[dict(title='SQLite',pageid=7,snippet='A <b>database</b> engine &amp; library')]}}
class Research(unittest.TestCase):
    setUpBase=test_release.Live.setUpBase
    runjob=test_release.Live.runjob
    def setUp(self):
        test_release.Live.setUp(self)
        self.enterContext(patch.object(runtime,'mode','live'))
        self.enterContext(patch.object(runtime,'local_only',False))
        self.enterContext(patch.object(runtime,'private',k.ROOT/'private'))
        self.enterContext(patch.dict(os.environ,SYNEDRIA_RESEARCH='1'))
        self.http=self.enterContext(patch.object(r,'request',return_value=sample))
    def api(self,op,**kw):
        return studio.api(self.db,self.u,True,dict(op=op,**kw))
    def search(self):
        return self.api('research',tool='wiki.en',query='SQLite',consent=True)[0]
    def test_consent(self):
        for tool,q,yes in [('wiki.en','q',False),('shell','q',True),('github','password=xyz',True)]:
            with self.assertRaises(ValueError):r.run('p','o',tool,q,yes)
        self.http.assert_not_called()
    def test_off(self):
        for attr,value in [('mode','demo'),('local_only',True)]:
            with patch.object(runtime,attr,value),self.assertRaises(ValueError):self.search()
        with patch.dict(os.environ,SYNEDRIA_RESEARCH='0'),self.assertRaises(ValueError):self.search()
        self.http.assert_not_called()
    def test_scope(self):
        x=r.run('p','o','wiki.en','SQLite',True)[0]['ticket']
        for p,o,ids in [('p','o2',[x]),('p2','o',[x]),('p','o',[x,x]),('p','o',['fake'])]:
            with self.assertRaises(ValueError):r.select(p,o,ids)
        with patch.object(r.time,'monotonic',return_value=1e15),self.assertRaises(ValueError):r.select('p','o',[x])
    def test_web(self):
        rows=list(r.results('web',dict(web=dict(results=[dict(url=u,title='Example',description='Long description') for u in ['javascript:bad','https://example.org','https://example.org']]))))
        self.assertEqual(len(rows),1)
        self.assertEqual(list(r.results('github',dict(items=[dict(html_url='https://github.com/a/b',full_name='a/b',description='A repo')])))[0]['title'],'a/b')
    def test_quote(self):
        x=self.search()
        self.assertEqual(x['excerpt'],'A database engine & library')
        checks=r.verify('[R1]「database engine」 [R1]「wrong text」 [R2] [R1]',[dict(x,id='R1')])
        self.assertEqual([c['matched'] for c in checks],[True,False,False,False])
    def test_failure(self):
        self.http.side_effect=TimeoutError()
        with self.assertRaises(ValueError):self.search()
    def test_council(self):
        x=self.search()
        self.ask.return_value='[R1]「database engine」'
        draft=self.api('command',text='快議 @Claude,Codex SQLite',research_ids=[x['ticket']])
        self.assertIn(x['excerpt'],draft['text'])
        sid=self.api('command',text=draft['quickReply']['items'][0]['action']['data'][4:])['text'].split()[-1]
        self.runjob(sid)
        self.assertEqual(['research' in call.args[1] for call in self.ask.call_args_list],[False,False,True])
        self.assertEqual(self.api('sources',id=sid)[0]['excerpt'],x['excerpt'])
        self.assertEqual(self.http.call_count,1)
        result=json.loads(self.db.execute('select result from jobs where id=?',(sid,)).fetchone()[0])
        self.assertTrue(result['checks']['研究引用存在且逐字吻合（不判定真偽）'])

class HTTP(unittest.TestCase):
    @patch('research.http.client.HTTPSConnection')
    def test_no_redirect(self,conn):
        conn.return_value.getresponse.return_value.status=302
        with self.assertRaises(ValueError):r.request('github','a b&c')
        self.assertEqual(conn.call_args.args[0],'api.github.com')
        self.assertEqual(conn.return_value.request.call_args.args,('GET','/search/repositories?q=a+b%26c&per_page=5'))
        conn.return_value.close.assert_called_once()
