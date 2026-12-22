"""測試全程使用暫存目錄和模擬回覆，不呼叫外部 CLI。"""
from pathlib import Path
import os,sqlite3,subprocess,sys,tempfile,unittest,contextlib,io,shutil
from unittest.mock import patch
import kairos046 as k
real_ask=k.ask

class Test(unittest.TestCase):
 def setUp(self):
    temp=tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.folder=Path(temp.name)
    self.switch('first')
    self.msg=[]
    self.calls=[]
    def room(key,after=0,msg=None):
        if msg:
            self.msg.append(dict(msg,id=len(self.msg)+1))
            return {'id':len(self.msg)}
        return {'messages':self.msg}
    def ask(i,h,*extra):
        if extra:
            self.calls.append((i,h))
            if i['label']=='拆解':return '{"Claude":"方案","Codex":"驗收","Grok":"反例","Gemini":"比較"}'
            return '## 決策草案'+chr(10)+'- 成果' if extra[-1] else i['label']+i['who']
        self.calls.append((i,h))
        return '## 決策草案\n- 採用 SQLite\n- 版本檢查' if i==2 else '模擬回覆'
    for mock in (patch.object(k,'room',room),patch.object(k,'ask',ask),patch.object(k,'preflight',lambda:'test')):
        mock.start();self.addCleanup(mock.stop)
    self.sid='aaaaaaaaaaaaaaaa'
    with contextlib.closing(sqlite3.connect(k.FILE)) as db:
        db.execute('create table lab_v1(seq integer primary key,sid text,who text,body text,published integer,created text)')
        for i in range(8):
            db.execute('insert into lab_v1 values(?,?,?,?,1,"2026")',(i+1,self.sid,['User','Claude','Codex','Claude'][i%4],ask(i%4-1,{})))
        db.commit()
    self.calls.clear()
    self.cli('init')
 def switch(self,name):
    k.ROOT=self.folder/name;k.DB=k.ROOT/'database';k.OUT=k.ROOT/'backups';k.DB.mkdir(parents=True);k.FILE=k.DB/'kairos.db'
 def cli(self,*args,answer='GO',tty=True):
    out=io.StringIO()
    with patch.object(sys,'argv',['kairos.py',*args]+(['--classic'] if args[0] in ('start','plan') and '--gemini-model' not in args else [])),patch('builtins.input',return_value=answer),patch.object(sys.stdin,'isatty',return_value=tty),contextlib.redirect_stdout(out):
        k.main()
    return out.getvalue()
 def approve(self,n):
    self.cli('memory','approve','M'+str(n),answer='APPROVE M'+str(n))
 def test_upgrade(self):
    self.assertIn('8 則',self.cli('init'))
    self.assertEqual(len(list(k.OUT.glob('*.db'))),2)
    self.assertIn(self.sid,self.cli('list'))
    self.assertTrue((k.OUT).is_dir())
 def test_origin(self):
    self.cli('memory','extract','--id',self.sid)
    self.assertIn('沒有新的',self.cli('memory','extract'))
    self.assertRaises(ValueError,self.approve,1)
    self.cli('memory','name','M1','db.engine')
    self.assertRaises(ValueError,self.cli,'memory','approve','M1',answer='APPROVE M1',tty=False)
    self.approve(1)
    self.assertIn('agent_inferred',self.cli('memory','preview'))
    self.assertNotIn('版本檢查',self.cli('memory','preview'))
    self.cli('memory','reject','M2',answer='REJECT M2')
    self.cli('memory','revoke','M1',answer='REVOKE M1')
    self.assertNotIn('SQLite',self.cli('memory','preview'))
 def test_conflict(self):
    for x in ('7','30'):self.cli('memory','add','backup.days',x)
    self.approve(1)
    self.assertRaises(ValueError,self.approve,2)
    self.cli('memory','add','backup.days','90')
    self.approve(3)
    self.assertIn('superseded',self.cli('memory','history','M1'))
 def test_context(self):
    for i,s in enumerate(('global','Claude','Codex','project')):
        self.cli('memory','add','key',s,'--scope',s)
        self.approve(i+1)
    self.cli('project','create','B')
    self.cli('start','--mode','debate','--project','B','other')
    self.assertEqual([x['scope'] for x in self.calls[0][1]['memory']],['global'])
    self.assertRaises(ValueError,self.cli,'show','--project','B','--id',self.sid)
    self.cli('follow','--mode','team','--id',self.sid,'再談')
    for i,h in self.calls[-3:]:
        self.assertEqual([m['scope'] for m in h['memory']],['project','Codex' if i["who"]=="Codex" else 'Claude','global'])
    self.assertEqual(len(self.msg),11)
 def test_backup(self):
    self.cli('memory','add','db.engine','SQLite');self.approve(1)
    self.assertIn('BACKUP PASS',self.cli('backup'))
    file=str(sorted(k.OUT.glob('*.db'))[-1])
    self.assertRaises(ValueError,self.cli,'restore',file,answer='RESTORE')
    self.switch('second')
    self.cli('restore',file,answer='RESTORE')
    self.assertIn('VERIFY PASS',self.cli('verify',file))
    self.assertIn('SQLite',self.cli('memory','preview'))
    self.cli('follow','--mode','debate','測試')
    self.assertIn('13 則',self.cli('verify'))
 def test_resume(self):
    with patch.object(k,'ask',side_effect=ValueError('timeout')):
        self.assertRaises(ValueError,self.cli,'start','--mode','debate','問題')
    self.cli('resume')
    self.assertEqual(len(self.msg),5)
 def test_blind(self):
    self.cli('start','問題','--mode','roundtable')
    self.assertEqual([len(x[1]['discussion']) for x in self.calls],[1,1,3,3,5])
    self.cli('memory','extract')
    self.assertIn('成果',self.cli('memory','pending'))
    self.cli('follow','繼續')
    self.assertEqual(len(self.msg),12)
 def test_switch(self):
    self.cli('start','問題','--mode','debate')
    self.assertEqual([x[0]['label'] for x in self.calls],['正方','反方','查核','裁決'])
    self.cli('follow','分工','--mode','team')
    self.assertEqual(self.calls[5][1]['assignment'],'方案')
    self.assertEqual(self.calls[6][1]['assignment'],'驗收')
    self.assertIn('team',self.cli('list'))
 def test_four(self):
    with patch.object(k.shutil,'which',return_value='/mock'):
        for mode,n in [('roundtable',9),('debate',4),('team',6)]:
            self.calls.clear()
            self.cli('start','--mode',mode,'--gemini-model','gemini-demo','模擬')
            self.assertEqual(len(self.calls),n)
            self.assertEqual({x[0]['who'] for x in self.calls},set(k.SCOPES[2:]))
 def test_upgrade_v2(self):
    self.cli('memory','add','trial.key','資料庫')
    self.approve(1)
    with contextlib.closing(sqlite3.connect(k.FILE)) as db:
        db.execute('drop table revisions')
        db.execute('alter table memories drop column expected_revision')
        db.execute('drop table runs')
        db.execute('pragma user_version=2')
    self.assertIn('8 則',self.cli('init'))
    self.assertIn('資料庫',self.cli('memory','preview'))
 def test_resume_after_restore(self):
    real=k.ask
    def fake(*args):
        if len(self.calls)==2:raise ValueError('offline')
        return real(*args)
    with patch.object(k,'ask',side_effect=fake):
        self.assertRaises(ValueError,self.cli,'start','議題','--mode','team')
    self.cli('backup')
    path=str(sorted(k.OUT.glob('*.db'))[-1])
    self.switch('second')
    self.cli('restore',path,answer='RESTORE')
    self.assertRaises(ValueError,self.cli,'resume','--mode','debate')
    self.cli('resume')
    self.assertEqual(len(self.calls),5)
    self.assertEqual(self.calls[2][1]['assignment'],'驗收')
 def test_menu(self):
    for i,m in enumerate(k.MODES,1):self.assertIn(k.MODES[m],self.cli('plan',answer=str(i)))
    self.assertRaises(ValueError,self.cli,'start','問題','--mode','team',answer='取消')
    self.assertEqual(len(self.msg),0)
 def test_legacy_rebase(self):
    self.cli('memory','extract')
    self.cli('memory','add','version.id','preserve')
    self.approve(3)
    with contextlib.closing(sqlite3.connect(k.FILE)) as db:
        db.execute('drop table revisions')
        db.execute('alter table memories drop column expected_revision')
        db.execute('pragma user_version=3')
        before=k.export(db)
    self.cli('init')
    with contextlib.closing(sqlite3.connect(k.FILE)) as db:
        self.assertEqual(k.digest(db,3),before)
        self.assertEqual(db.execute('pragma user_version').fetchone(),(4,))
        self.assertEqual(k.head(db,'AI-Lab','project','version.id'),3)
    self.cli('memory','name','M1','new.key')
    self.assertRaises(ValueError,self.approve,1)
    self.cli('memory','rebase','M1',answer='REBASE M1')
    self.assertNotIn('採用 SQLite',self.cli('memory','preview'))
    self.approve(1)
    self.assertIn('採用 SQLite',self.cli('memory','preview'))
    self.assertIn('rebase rev',self.cli('memory','history','M1'))
 def test_complete(self):
    body='\n'.join('## '+h+'\n完整測試內容' for h in k.HEADINGS)
    self.assertFalse(k.missing(body))
    self.assertTrue(k.missing('## 決策草案\n- 未完成'))
    self.assertEqual(k.budget({'label':'交叉評論'},False),800)
    self.assertEqual(k.budget({'label':'整合交付'},True),4000)
    with patch.object(k,'ask',return_value=body):
        self.assertIn('NEEDS_REVIEW',self.cli('start','問題','--mode','team','--must','ABA'))
        self.assertIn('缺文字 ABA',self.cli('report'))
        self.assertIn('章節齊備',self.cli('follow','--mode','team','問題'))
 def test_aba100(self):
    with contextlib.closing(sqlite3.connect(k.FILE)) as c,contextlib.redirect_stdout(io.StringIO()),patch('builtins.input',side_effect=lambda t:t.split('輸入 ')[1].split(' >')[0]),patch.object(sys.stdin,'isatty',return_value=True):
        key=('AI-Lab','project','key')
        for n in range(100):
            with c:
                k.propose(c,*key,'舊')
                k.propose(c,*key,'新')
            b=2*n+2
            k.review(c,key[0],b,'approve')
            k.review(c,key[0],b,'revoke')
            self.assertRaisesRegex(ValueError,'版本衝突',k.review,c,key[0],b-1,'approve')
            self.assertEqual(k.revision(c,key),b)
            self.assertIsNone(k.head(c,*key))
        self.assertEqual(c.execute("select count(*) from events where action in ('approve','revoke')").fetchone()[0],200)
 def test_concurrent_and_fault(self):
    import concurrent.futures, threading
    key=('AI-Lab','project','flag')
    local=threading.local()
    def confirm(t):
        if getattr(local,'gate',None):local.gate.wait(timeout=8)
        return t.split('輸入 ')[1].split(' >')[0]
    with contextlib.closing(sqlite3.connect(k.FILE)) as c,contextlib.redirect_stdout(io.StringIO()),patch('builtins.input',side_effect=confirm),patch.object(sys.stdin,'isatty',return_value=True):
        for i in range(20):
            with c:
                k.propose(c,*key,'A')
                k.propose(c,*key,'B')
            gate=threading.Barrier(2)
            def worker(id):
                local.gate=gate
                with contextlib.closing(sqlite3.connect(k.FILE)) as second:
                    try:k.review(second,key[0],id,'approve');return 'ok'
                    except ValueError as e:
                        self.assertIn('衝突',str(e));return 'conflict'
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(worker,[3*i+1,3*i+2])),['conflict','ok'])
            self.assertEqual(k.revision(c,key),i+1)
            with c:k.propose(c,*key,'C')
            old=k.export(c)
            c.execute("CREATE TEMP TRIGGER stop_insert BEFORE INSERT ON events WHEN NEW.action='approve' BEGIN SELECT RAISE(ABORT,'fault');END")
            self.assertRaises(sqlite3.IntegrityError,k.review,c,key[0],3*i+3,'approve')
            self.assertEqual(k.export(c),old)
            c.execute('drop trigger stop_insert')
 def test_scope_revision(self):
    for s in ('project','Claude','global'):self.cli('memory','add','a.key','test','--scope',s)
    self.approve(1)
    with contextlib.closing(sqlite3.connect(k.FILE)) as db:
        self.assertEqual(k.revision(db,('AI-Lab','Claude','a.key')),0)
        self.assertEqual(k.revision(db,('*','global','a.key')),0)
        self.assertEqual(k.revision(db,('AI-Lab','project','a.key')),1)
        self.assertRaises(sqlite3.IntegrityError,db.execute,'delete from revisions')
 def test_migration_failure(self):
    with contextlib.closing(sqlite3.connect(k.FILE)) as c:
        c.execute('drop table revisions')
        c.execute('alter table memories drop column expected_revision')
        c.execute('pragma user_version=3')
        original=k.export(c)
        with patch.object(k,'check_revision_table',side_effect=ValueError('injected')):
            self.assertRaisesRegex(ValueError,'injected',k.migrate,c)
        self.assertEqual(c.execute('pragma user_version').fetchone(),(3,))
        self.assertEqual(k.export(c),original)
        self.assertNotIn('expected_revision',[r[1] for r in c.execute('pragma table_info(memories)')])
 def test_long_debate(self):
    with patch.object(k.shutil,'which',return_value='mock'),patch.object(k,'ask',side_effect=['正','反','查',ValueError('too-long')]):
        self.assertRaises(ValueError,self.cli,'start','--mode','debate','--gemini-model','gemini-4-neon-medium','題目')
    body='判'*8000+'結論'
    with patch.object(k.shutil,'which',return_value='mock'),patch.object(k,'ask',real_ask),patch.object(k.subprocess,'run',return_value=subprocess.CompletedProcess([],0,body.encode(),b'')) as runner:
        self.assertIn('DONE',self.cli('resume'))
        self.assertEqual(runner.call_count,1)
        self.assertEqual(runner.call_args.args[0][0],'codex')
        self.assertIn('1200',runner.call_args.kwargs['input'].decode())
    self.assertIn(body,self.cli('show'))
    self.assertEqual(len(self.msg),5)
    self.assertIn('長文節錄',self.msg[-1]['body'])
    self.assertIn('結論',self.msg[-1]['body'])
 def test_overflow_cache(self):
    with patch.object(k,'ask',return_value='長'*20001) as a:
        for _ in range(2):
            self.assertRaisesRegex(ValueError,'20000',k.final_answer,self.sid,[(55,)],{}, {},'')
        self.assertEqual(a.call_count,1)
    self.assertEqual(len(next((k.ROOT/'artifacts'/'finals').glob('*.txt')).read_text()),20001)
 def test_reuse(self):
    with patch.object(k,'ask',return_value='判'*20000) as a:
        for _ in range(2):
            self.assertEqual(len(k.final_answer(self.sid,[(55,)],{}, {},'')),20000)
        self.assertEqual(a.call_count,1)
if __name__=='__main__':unittest.main(verbosity=2)
