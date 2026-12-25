import os, subprocess, sys, tempfile, unittest
from pathlib import Path
import discord_council as dc


class Council(unittest.TestCase):
    def test_scope(self):
        cfg={'owner':1,'guild':2,'channel':3}
        self.assertTrue(dc.allowed(cfg,1,2,3))
        for args in [(4,2,3),(1,4,3),(1,2,4),(1,None,3)]:
            self.assertFalse(dc.allowed(cfg,*args))

    def test_chunks(self):
        t='🦉評估'*1800
        parts=list(dc.chunks(t))
        self.assertEqual(''.join(parts),t)
        self.assertTrue(all(len(x.encode('utf-16-le'))<=3400 for x in parts))

    def test_unsafe_inputs(self):
        for args in [('取消','Claude','a'),('快議','Claude x','a'),('快議','Claude','password=demo')]:
            with self.assertRaises(ValueError):dc.command(*args)
        with self.assertRaises(ValueError):
            dc.validate(dict(owner=10**17,guild=10**17,channel=10**17,hook='https://invalid.example'))

    def test_no_local_egress(self):
        with tempfile.TemporaryDirectory() as home:
            env=dict(os.environ,SYNEDRIA_HOME=home,SYNEDRIA_LOCAL_ONLY='1')
            subprocess.run(['./synedria','init'],env=env,check=True)
            p=subprocess.run(['./synedria','discord'],env=env,capture_output=True,text=True)
            self.assertIn('Local-only mode disables Discord',p.stderr)

    def test_owner_to_studio(self):
        # Independent workspace, real SQLite and worker, no Discord or provider calls.
        with tempfile.TemporaryDirectory() as home:
            env=dict(os.environ,KAIROS_HOME=home,SYNEDRIA_HOME=home,PYTHONPATH=str(Path('app').resolve()))
            subprocess.run(['./synedria','init'],env=env,check=True)
            subprocess.run([sys.executable,'-B','-c',"""
import re,engine as e,studio,discord_council as dc,runtime
runtime.mode='demo'
runtime.notify=runtime.room=False
uid='local-owner'
src='Discord:123:456:789'
def call(event,text,source=src):
    return dc.invoke(uid,source,event,text)
def draft(event,mode):
    text=call(event,dc.command(mode,'Claude,Codex,Gemini','SQLite 記憶版本核准'))
    assert '記憶 0 筆' in text
    return re.search('確認 ([a-f0-9]{10})',text)[1]
code=draft(1,'快議')
assert '取消' in call(2,'取消 '+code)
code=draft(3,'快議')
assert '原入口' in call(4,'確認 '+code,src+'1')
sid=call(5,'確認 '+code).split()[-1]
try: call(5,'確認 '+code)
except ValueError: pass
else: raise AssertionError('duplicate accepted')
with e.db() as c:
    assert c.execute("select count(*) from jobs where mode='line46'").fetchone()[0]==1
    dc.snapshot(uid,sid,dict(action='pause',version=0))
    assert not e.claim(c,uid)
    studio.api(c,uid,True,dict(op='control',id=sid,action='note',version=1,text='請檢視等待事件',share=True))
    assert dc.snapshot(uid,sid)['live']['notes'][0]['start']==1
    dc.snapshot(uid,sid,dict(action='resume',version=2))
    assert e.claim(c,uid)==sid
    e.time.sleep=lambda *_:None
    e.execute(c,uid,sid)
    p=studio.api(c,uid,True,dict(op='panel',id=sid))
    assert p['state']=='done' and len(p['turns'])==4,p['status']
    assert not c.execute('select count(*) from outbox').fetchone()[0]
assert sid in dc.follow_up(uid,sid,'Codex','Why?')
code=draft(6,'盲評')
sid=call(7,'確認 '+code).split()[-1]
try:dc.snapshot(uid,sid,dict(action='note',text='X',version=0,share=True))
except ValueError:pass
else:raise AssertionError('blind intervention')
assert dc.reviews(uid)==(0,0)
"""],env=env,check=True)
