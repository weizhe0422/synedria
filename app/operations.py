"""Opt-in local operations. Never start a council from a health check."""
import argparse
import getpass
import json
import os
from pathlib import Path
import plistlib
import sqlite3
import subprocess
import sys
import time
import http.client

import engine
import kairos046 as k
import manager
import roster
import runtime
import vault
from gateway040 import need

META = 'https://api.meta.ai/v1/chat/completions'
LABEL = 'org.synedria.studio'


def muse(args):
    parser = argparse.ArgumentParser(prog='synedria muse')
    parser.add_argument('action',choices=['add','key','check','test'])
    parser.add_argument('--model',default='muse-spark-1.3')
    a = parser.parse_args(args)
    if a.action=='add':
        roster.save(dict(name='Muse',adapter='chat',role='跨領域分析師',personality='比較不同解釋，列出反例與可區分它們的證據。',
                         model=a.model,endpoint=META,enabled=False,line=True),True)
        return print('Muse added (disabled). Run synedria muse key, then synedria muse test.')
    profile = roster.read().get('Muse')
    need(profile and profile['adapter']=='chat' and profile['endpoint']==META,'Check Muse profile and endpoint')
    if a.action=='key':
        need(sys.stdin.isatty(),'Use an interactive terminal')
        key = getpass.getpass('Meta Model API key (stored locally, plaintext 0600) > ').strip()
        need(key and key.isascii() and key.isprintable(),'Invalid key')
        manager.save(roster.provider_file('Muse'),json.dumps(dict(endpoint=META,key=key)).encode())
        return
    need(not runtime.local_only,'External model disabled in local-only mode')
    need(roster.api_token(profile),'Set KAIROS_MUSE_KEY or run synedria muse key')
    if a.action=='check':
        return print('Configuration OK · no network request')
    need(input('One paid request to Meta, synthetic prompt only. Type TEST > ')=='TEST','Cancelled')
    try:
        answer = roster.chat(profile,'Reply with exactly SYNEDRIA_OK')
    except Exception:
        raise ValueError('Meta request failed. Check model, billing, connectivity and key. No retry.') from None
    need(answer=='SYNEDRIA_OK','Unexpected reply. No retry.')
    print('Muse PASS · enable separately with synedria agent enable Muse')


def plist(live=False,line=False):
    need(not line or (live and not runtime.local_only),'LINE requires live mode and external access')
    args = [sys.executable,'-B',str(Path(__file__).resolve().with_name('main.py')),'serve']
    if live:args.append('--live')
    if line:args.append('--line')
    env = dict(KAIROS_HOME=str(k.ROOT),SYNEDRIA_LOCAL_ONLY=str(int(runtime.local_only)),
               PATH=f'{Path.home()}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin')
    return dict(Label=LABEL,ProgramArguments=args,EnvironmentVariables=env,RunAtLoad=True,
                KeepAlive=True,ThrottleInterval=30,ExitTimeOut=270,
                StandardErrorPath=str(k.ROOT/'service.err'),StandardOutPath=str(k.ROOT/'service.out'))


def service(args):
    parser = argparse.ArgumentParser(prog='synedria service')
    parser.add_argument('action',choices=['preview','install','remove','status'])
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--line',action='store_true')
    a = parser.parse_args(args)
    config = plist(a.live,a.line)
    if a.action=='preview':return print(json.dumps(config,indent=2))
    need(sys.platform=='darwin','Requires a logged-in macOS desktop')
    path = Path.home()/'Library/LaunchAgents'/(LABEL+'.plist')
    domain = 'gui/'+str(os.getuid())
    def ctl(*cmd):
        return subprocess.run(['/bin/launchctl',*cmd],capture_output=True).returncode
    active = ctl('print',domain+'/'+LABEL)==0
    if a.action=='status':return print('loaded' if active else 'not loaded')
    if a.action=='remove':
        need(path.is_file() and not path.is_symlink(),'Missing or invalid plist')
        old = plistlib.loads(path.read_bytes())
        need(old.get('Label')==LABEL and old.get('EnvironmentVariables',{}).get('KAIROS_HOME')==str(k.ROOT),'Different workspace')
        with engine.db() as c:vault.ready(c)
        need(not active or ctl('bootout',domain+'/'+LABEL)==0,'Could not stop service')
        path.unlink()
        return print('Removed. Workspace retained.')
    need(not active and not path.exists() and not path.is_symlink(),'Existing service. Remove it first.')
    need(not manager.port(runtime.port),'Studio port busy')
    if a.line:
        manager.config()
        need(not manager.port(8787),'LINE port busy')
    if a.live:need(input('Start live at login with possible charges. Type LIVE > ')=='LIVE','Cancelled')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:plistlib.dump(config,f)
    if ctl('bootstrap',domain,str(path)):
        path.unlink()
        raise ValueError('Could not register LaunchAgent')
    print('Registered. Run synedria health after startup.')


def health():
    with engine.db() as c:
        db_ok = c.execute('pragma quick_check').fetchall()==[('ok',)]
        unknown = c.execute("select count(*) from jobs where state='unknown'").fetchone()[0]
    conn = http.client.HTTPConnection('127.0.0.1',runtime.port,timeout=3)
    try:
        conn.request('GET','/')
        r = conn.getresponse()
        studio = r.status==200 and b'Synedria' in r.read(65536)
    except (OSError,http.client.HTTPException):
        studio = False
    finally:
        conn.close()
    latest = vault.latest()
    age = int(time.time()-latest[0].stat().st_mtime) if latest else None
    export_ok = None
    if vault.export_enabled():
        try:
            cfg = json.loads((runtime.private/'auto-export.json').read_text())
            export_ok = bool(latest and (Path(cfg['destination'])/('synedria-'+latest[0].name+'.syn')).is_file())
        except (OSError,KeyError,ValueError):
            export_ok = False
    print(json.dumps(dict(latest_export_present=export_ok,database=db_ok,studio=studio,port=runtime.port,unknown_jobs=unknown,
                          snapshot_age_seconds=age,encrypted_exports=vault.export_enabled())))
    if export_ok is False or not db_ok or not studio or unknown or age is None or age>7200:raise SystemExit(1)


def exports(args):
    config = runtime.private/'auto-export.json'
    if args==['off']:
        config.unlink(missing_ok=True)
        return print('Automatic encrypted copies disabled. Existing copies retained.')
    need(len(args)==2,'Use backup-auto DESTINATION PASSWORD_FILE or backup-auto off')
    dest,key = [Path(s).expanduser().resolve(strict=True) for s in args]
    need(dest.is_dir() and not key.is_relative_to(dest) and not dest.is_relative_to(k.ROOT),'Separate the destination, workspace and key')
    settings = dict(destination=str(dest),key=str(key))
    print(vault.encrypted_copy(vault.snapshot(),settings))
    manager.save(config,json.dumps(settings).encode())
