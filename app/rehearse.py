"""Restore an existing vault into a disposable, private HOME. No live services."""
import os, sys, tempfile, subprocess, sqlite3, contextlib
from pathlib import Path
import vault, kairos046 as k, roster
from gateway040 import need
def main():
    os.umask(0o077)
    if len(sys.argv)!=2:sys.exit("python3 rehearse.py 快照目錄")
    src=Path(sys.argv[1]).expanduser().resolve()
    m=vault.inspect(src)
    with tempfile.TemporaryDirectory(prefix='kairos-restore-') as tmp:
        base=Path(tmp).resolve()/'Kairos'
        subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('deploy.py')),'restore',str(src)],
            env=dict(os.environ,HOME=tmp,KAIROS_HOME=str(base),KAIROS_DRILL='yes'),input='RESTORE\n',text=True,check=True)
        db=base/'database/kairos.db'
        need(k.inspect_copy(db)==m['digest'],'還原資料不一致')
        need(roster.read(src/'agents')==roster.read(base/'config/agents'),'角色不一致')
        with contextlib.closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
            for table in ('meetings','lab_v1','memories','events','jobs','runs','revisions'):
                print(table,c.execute('select count(*) from '+table).fetchone()[0])
            need(not c.execute("select 1 from jobs where mode='line46' and state in ('unknown','calling','queued')").fetchone(),'快照有未結任務，請對帳')
            need(not c.execute("select 1 from outbox o join jobs j on j.id=o.job where j.mode='line46' and o.state='pending'").fetchone(),'仍有通知待處理')
    print('REHEARSAL PASS · 已核對資料與角色，暫存副本已清除。未測 CLI、Room、網路及重開機。')
if __name__=='__main__':main()
