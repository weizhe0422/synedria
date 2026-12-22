import unittest
import test_release, studio, knowledge, engine, kairos046 as k


class Session(unittest.TestCase):
    setUpBase=test_release.Live.setUpBase
    setUp=test_release.Live.setUp
    command=test_release.Live.command
    draft=test_release.Live.draft
    start=test_release.Live.start
    runjob=test_release.Live.runjob

    def api(self, op, **kwargs):
        return studio.api(self.db,self.u,True,dict(op=op,**kwargs))

    def test_pause_inside_turn(self):
        sid=self.start()
        def reply(*args):
            if self.ask.call_count==1:
                self.api('control',id=sid,action='pause',version=1)
            return '待查'
        self.ask.side_effect=reply
        self.runjob(sid)
        p=self.api('panel',id=sid)
        self.assertEqual(len(p['turns']),1)
        self.assertTrue(p['live']['paused'])
        self.assertIsNone(engine.claim(self.db,self.u))
        v=p['live']['version']
        note=dict(id=sid,action='note',text='請核對樣本',version=v)
        with self.assertRaises(ValueError):self.api('control',**note)
        self.api('control',**note,share=True)
        with self.assertRaises(ValueError):self.api('control',**note,share=True)
        self.api('control',id=sid,action='resume',version=v+1)
        self.runjob(sid)
        self.assertEqual(self.ask.call_count,5)
        self.assertNotIn('請核對樣本',str(self.ask.call_args_list[0]))
        self.assertIn('請核對樣本',str(self.ask.call_args_list[1]))
        self.assertEqual(self.api('panel',id=sid)['state'],'done')
        with self.assertRaises(ValueError):self.api('control',id=sid,action='pause',version=0)

    def test_blind_and_scope(self):
        sid=self.start('盲評 @Claude,Codex,Gemini 歷史')
        with self.assertRaises(ValueError):self.api('control',id=sid,action='note',version=0,share=True,text='我是 A')
        with self.assertRaises(ValueError):self.api('panel',id='other')
        self.api('control',id=sid,action='pause',version=0)
        self.assertIsNone(engine.claim(self.db,self.u))
        self.runjob(self.start())

    def test_decision_chain(self):
        sid=self.start()
        item=dict(id=sid,version=0,決策='A 廠採 v1',理由='現場版本',異議與替代='B 廠用 v2',前提='獨立部署',複查日='2030-02-03',結果='')
        with self.assertRaises(ValueError):self.api('decision',**item)
        self.runjob(sid)
        self.api('decision',**item)
        with self.assertRaises(ValueError):self.api('decision',**item)
        key='decision.'+sid
        self.assertFalse(knowledge.select(self.db,engine.P,key))
        def approve():
            i=self.db.execute('select max(id) from memories where fact_key=?',(key,)).fetchone()[0]
            k.review(self.db,engine.P,i,'approve',human=True)
            return i
        first=approve()
        with self.assertRaises(ValueError):self.api('decision',**item)
        item.update(version=1,結果='已驗證')
        self.api('decision',**item)
        second=approve()
        self.assertEqual(self.db.execute('select supersedes from memories where id=?',(second,)).fetchone()[0],first)
        self.assertIn('已驗證',knowledge.select(self.db,engine.P,key)[0]['content'])
        self.assertFalse(knowledge.select(self.db,'Other',key))

    def test_site_baselines(self):
        # Two authorized decisions for distinct production sites. The newest
        # global decision must never replace the earlier site's baseline.
        for site,version in [('Northgate','v1'),('Southgate','v2')]:
            sid=self.start('快議 @Claude,Codex '+site)
            self.runjob(sid)
            self.api('decision',id=sid,version=0,決策=site+' '+version,理由='verified manifest',
                     異議與替代='',前提='',複查日='',結果='')
            i=self.db.execute('select max(id) from memories').fetchone()[0]
            k.review(self.db,engine.P,i,'approve',human=True)
        selected=knowledge.select(self.db,engine.P,'Northgate')
        self.assertEqual(len(selected),1)
        self.assertIn('Northgate v1',selected[0]['content'])
        self.assertNotIn('Southgate',selected[0]['content'])


class Stream(unittest.TestCase):
    def test_chunks(self):
        import session, io
        chunk=b'data: {"choices":[{"delta":{"content":"hello"}}]}\n\n'
        end=b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n'
        with session.capture('test'):
            self.assertEqual(session.stream(io.BytesIO(chunk+end)), 'hello')
            self.assertEqual(session.preview['test'],'hello')
        self.assertNotIn('test',session.preview)
        with self.assertRaises(ValueError):
            session.stream(io.BytesIO(chunk))
