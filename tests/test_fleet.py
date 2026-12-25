import os
import json
import threading
import unittest
from unittest.mock import patch
import engine as e, fleet, runtime, studio, observatory, test_release, kairos046 as k


class Fleet(unittest.TestCase):
    setUpBase=test_release.Live.setUpBase
    command=test_release.Live.command
    draft=test_release.Live.draft
    start=test_release.Live.start
    runjob=test_release.Live.runjob

    def setUp(self):
        test_release.Live.setUp(self)
        self.enterContext(patch.object(runtime,'mode','live'))
        self.enterContext(patch.object(runtime,'private',k.ROOT/'private'))
        self.enterContext(patch.dict(os.environ,SYNEDRIA_PARALLEL='4'))

    def board(self):
        return studio.api(self.db,self.u,True,dict(op='fleet'))

    def test_four_overlap_and_order(self):
        barrier=threading.Barrier(4,timeout=4)
        def answer(step,info,*_):
            if step['cut']==0:
                barrier.wait()
                self.assertEqual(len(info['discussion']),1)
            else:
                self.assertEqual(len(info['discussion']),5)
            return step['who']
        self.ask.side_effect=answer
        sid=self.start()
        self.runjob(sid)
        cfg,h=k.current(self.db,sid)
        self.assertEqual([r[1] for r in h[1:]],[s['who'] for s in cfg['steps']])
        self.assertTrue(all(t['attempts']==1 for t in cfg['trace'].values()))
        self.assertFalse(self.board()['jobs'])

    def test_parallel_blind(self):
        self.runjob(self.start('盲評 @Claude,Codex,Gemini,Grok 案件'))
        self.assertEqual(self.ask.call_count,9)
        for args in self.ask.call_args_list[4:8]:
            s,d=args.args[:2]
            self.assertNotIn(s['who'],s['order'])
            self.assertEqual(len(d['discussion']),4)
            self.assertNotIn('participants',d['team'])

    def test_partial_failure_recovery(self):
        def answer(step,*_):
            if step['who']=='Codex':raise TimeoutError
            return 'saved text'
        self.ask.side_effect=answer
        sid=self.start()
        e.claim(self.db,self.u)
        self.assertFalse(e.execute(self.db,self.u,sid))
        board=self.board()
        self.assertEqual(board['jobs'][0]['state'],'unknown')
        self.assertNotIn('saved text',str(board))
        self.assertEqual([t['state'] for t in board['jobs'][0]['seats']],
                         ['saved','unknown','saved','saved','waiting'])
        self.assertIsNone(e.claim(self.db,self.u))
        self.ask.side_effect=None
        with self.db:self.db.execute("update jobs set state='calling' where id=?",(sid,))
        self.assertTrue(e.execute(self.db,self.u,sid,True))
        self.assertEqual(self.ask.call_count,6)
        self.assertEqual(self.ask.call_args_list[4].args[0]['who'],'Codex')

    def test_paused_batch(self):
        def answer(step,*_):
            if step['who']=='Codex':
                with e.db() as c:
                    studio.api(c,self.u,True,dict(op='control',id=sid,action='pause',guard=0))
            return 'ok'
        sid=self.start()
        self.ask.side_effect=answer
        self.runjob(sid)
        self.assertTrue(self.board()['jobs'][0]['paused'])
        self.assertEqual(len(k.current(self.db,sid)[1]),5)
        for action in ('note','resume'):
            p=studio.api(self.db,self.u,True,dict(op='panel',id=sid))
            studio.api(self.db,self.u,True,dict(op='control',action=action,id=sid,
                version=p['live']['version'],text='new note',share=True))
        self.runjob(sid)
        self.assertEqual(self.ask.call_count,5)
        self.assertIn('new note',str(self.ask.call_args_list[-1]))

    def test_serial_override(self):
        with patch.dict(os.environ,SYNEDRIA_PARALLEL='1'):
            sid=self.start()
            self.assertEqual(self.board()['jobs'][0]['width'],1)
            self.runjob(sid)

    def test_dependent_debate(self):
        self.start('辯論 @Claude,Codex,Gemini,Grok 部署')
        self.assertEqual(self.board()['jobs'][0]['width'],1)

    def test_bad_limit(self):
        with patch.dict(os.environ,SYNEDRIA_PARALLEL='5'):
            self.assertRaises(ValueError,fleet.capacity)

    def test_inbox_scope(self):
        for project in (e.P,'Other'):
            observatory.control(project,'Alex','proposer',dict(op='submit',topic='restricted'))
        board=self.board()
        self.assertEqual(len(board['requests']),1)
        self.assertNotIn('restricted',str(board))
        req=board['requests'][0]
        self.assertEqual(studio.api(self.db,self.u,True,dict(op='proposal',id=req['id']))['topic'],'restricted')
        self.assertRaises(ValueError,studio.api,self.db,self.u,True,dict(op='proposal',id='missing'))
