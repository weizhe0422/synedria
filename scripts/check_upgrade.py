"""Qualification against archived releases. Allocate a fresh HOME and never read user workspaces."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import zipfile

BASE=Path(__file__).resolve().parents[1]
ARTIFACTS={'beta.6':'35a30e6c406b7f733a0e5657a2345a9b44a1dce5f422e8fef14d2e29e39783c4',
           'beta.7':'86ab84f5df8b211d03aafc751d4d10339adeb7c29e24f5e1e8b8251a89375f93'}


def check(ok):
    if not ok:raise RuntimeError('Upgrade or rollback rehearsal failed')


def check_upgrade(installer):
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp)
        workspace=home/'workspace'
        env=dict(HOME=tmp,PATH=os.environ['PATH'],SYNEDRIA_HOME=str(workspace),KAIROS_HOME=str(workspace),
                 PYTHONUTF8='1',PYTHONNOUSERSITE='1')
        apps=[]
        for tag,digest in ARTIFACTS.items():
            artifact=BASE/'docs'/('Synedria-CE-1.0.0-'+tag+'.zip')
            check(hashlib.sha256(artifact.read_bytes()).hexdigest()==digest)
            with zipfile.ZipFile(artifact) as z:
                for name in z.namelist():
                    if name.startswith('synedria/app/'):z.extract(name,home/tag)
            apps.append([sys.executable,'-B',str(home/tag/'synedria/app/main.py')])
        def run(cmd,*args,root=workspace,stdin=''):
            return subprocess.run(cmd+list(args),cwd=tmp,check=True,text=True,input=stdin,capture_output=True,
                                  env=dict(env,KAIROS_HOME=str(root),SYNEDRIA_HOME=str(root)),timeout=60).stdout.strip()
        b6,b7=apps
        rc=[str(home/'.local/bin/synedria')]
        run(b6,'init','--project','Field')
        note=home/'fixture.txt'
        note.write_text('Synthetic observation before upgrade',encoding='utf-8')
        run(b6,'ingest',str(note))
        token=run(b6,'token')
        def digest(cmd,root=workspace):
            return next(line for line in run(cmd,'status',root=root).splitlines() if line.startswith('SHA256 '))
        expected=digest(b6)
        for cmd in apps:
            check(run(cmd,'token')==token and digest(cmd)==expected)
        saved=run(b7,'snapshot').splitlines()[-1]
        check('REHEARSAL PASS' in run(b7,'drill',saved))
        run(['sh',str(installer)])
        check('1.0.0-rc.1'==run(rc,'--version') and run(rc,'token')==token and digest(rc)==expected)
        check('REHEARSAL PASS' in run(rc,'drill',saved))
        run(rc,'upgrade-cases')
        current=run(rc,'snapshot').splitlines()[-1]
        check("'schema': 6" in run(rc,'drill',current))
        run(rc,'restore',current,'--project','Field',root=home/'new',stdin='RESTORE\n')
        check(digest(rc,home/'new')==digest(rc))
        run(b7,'restore',saved,'--project','Field',root=home/'rollback',stdin='RESTORE\n')
        check(digest(b7,home/'rollback')==expected)
        print('UPGRADE PASS · Beta 6 → Beta 7 → RC1 · Schema 5 → 6 · isolated restore + Beta 7 rollback')


if __name__=='__main__':check_upgrade(Path(sys.argv[1]).resolve())
