"""Synedria community launcher. One owner and one active project per data root."""
import argparse,contextlib,os,sys,json,shutil,threading,time,signal,sqlite3,re,secrets
from pathlib import Path
import runtime,engine as e,studio,manager,roster,line046 as line,kairos046 as k,extension,vault,gateway040 as g
from gateway040 import need

def fresh(project):
    need(not k.FILE.exists() and not roster.DIR.exists(),'Already initialized. Use serve.')
    k.DB.mkdir(parents=True,exist_ok=True)
    with line.lock('.line46.lock'),contextlib.closing(sqlite3.connect(k.FILE)) as c:
        with contextlib.redirect_stdout(None):k.install_schema(c)
        with contextlib.redirect_stdout(None):g.migrate(k,c,k.export(c))
        if project!='AI-Lab':
            with c:c.execute('insert into projects values(?)',(project,))
        g.identity(c,'local','local-owner',True)
        shutil.copytree(roster.DEFAULTS,roster.DIR)
    configure(project)

def configure(project):
    manager.save(k.ROOT/'project',project.encode())
    studio.token()
    print('READY',project,k.ROOT)

def owner(c):
    rows=c.execute("select account from identities where channel='line' and active=1").fetchall()
    need(len(rows)<=1,'Multiple active LINE identities. Inspect manually.')
    if rows:return rows[0][0]
    if not c.execute("select 1 from identities where channel='local' and account='local-owner'").fetchone():
        g.identity(c,'local','local-owner',True)
    g.owner(c,'local','local-owner')
    return 'local-owner'

def link():
    secret,token,uid=manager.credentials()
    need(input('Bind your personal LINE account? Type BIND > ')=='BIND','Cancelled')
    with line.lock('.line46.lock'),e.db() as c:
        old=owner(c)
        need(old in ('local-owner',uid),'Owner mismatch')
        vault.ready(c)
        with g.transaction(c):
            if old=='local-owner':
                c.execute("update identities set channel='line',account=? where channel='local' and account='local-owner'",(uid,))
            c.execute("update jobs set state='cancelled' where mode='draft46' and state='queued'")
        manager.save(manager.CREDS,e.dump(dict(uid=uid,secret=secret,token=token,tunnel='')).encode())

def local(uid,discord_service=None):
    stop=threading.Event()
    with line.lock('.line46.lock'),studio.server(uid,True,runtime.port) as http:
        http.timeout=.4
        with e.db() as c:
            with line.lock('.chair.lock'):e.quarantine(c,uid)
        def work():
            with e.db() as c:
                while not stop.wait(.25):
                    try:
                        with line.lock('.chair.lock'):
                            sid=e.claim(c,uid)
                            if sid:e.execute(c,uid,sid)
                    except BlockingIOError:continue
                    except Exception as err:print('Worker',type(err).__name__,flush=True)
        tasks=[threading.Thread(target=work),threading.Thread(target=vault.scheduled,args=(stop,))]
        if discord_service:
            tasks.append(threading.Thread(target=discord_service,args=(stop,)))
        for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,lambda *_:stop.set())
        for t in tasks:t.start()
        print('Studio ready',runtime.mode,'http://127.0.0.1:'+str(runtime.port),flush=True)
        try:
            while not stop.is_set() and all(t.is_alive() for t in tasks):http.handle_request()
        finally:
            stop.set()
            for t in tasks:t.join()

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(prog='synedria',description='Synedria Community Edition v1.0.0-rc.1 • Private AI council')
    ap.add_argument('--version',action='version',version='1.0.0-rc.1')
    sub=ap.add_subparsers(dest='cmd',required=True)
    for cmd in ('init','restore','demo','serve','recover'):
        a=sub.add_parser(cmd)
        if cmd=='restore':a.add_argument('snapshot')
        if cmd in ('restore','init','demo'):a.add_argument('--project',default='AI-Lab')
        if cmd in ('serve','recover','demo'):a.add_argument('--port',type=int,default=None)
        if cmd in ('serve','recover'):
            a.add_argument('--live',action='store_true')
            a.add_argument('--line',action='store_true')
            a.add_argument('--openab',action='store_true')
        if cmd=='recover':a.add_argument('sid')
    sub.add_parser('discord-setup')
    dc=sub.add_parser('discord',help='Nyx Discord Council + local Studio')
    dc.add_argument('--live',action='store_true')
    dc.add_argument('--register',action='store_true',help='Register dedicated Nyx guild commands')
    dc.add_argument('--port',type=int)
    member=sub.add_parser('member')
    member.add_argument('name')
    member.add_argument('role',choices=['observer','proposer','revoke'])
    for cmd in ('setup','start','status','token','rotate','snapshot','link-line','upgrade-cases'):sub.add_parser(cmd)
    for cmd in ('mcp','reviews'):
        sub.add_parser(cmd).add_argument('--details', action='store_true')
    sub.add_parser('acceptance',help='Isolated four-seat rehearsal').add_argument('--live',action='store_true')
    soak=sub.add_parser('soak',help='Sample local health every five minutes')
    soak.add_argument('--hours',type=int,default=72)
    soak.add_argument('--port',type=int)
    sub.add_parser('health').add_argument('--port',type=int)
    for cmd in ('service','backup-auto','muse','seal','unseal','search','ingest','drill','report','agent','channel','compare'):
        sub.add_parser(cmd).add_argument('args',nargs=argparse.REMAINDER)
    a=ap.parse_args()
    need(sys.version_info>=(3,11),'Python 3.11+ required')
    personal=(Path.home()/'Kairos').resolve()
    source=Path(__file__).resolve().parents[1]
    need(not k.ROOT.is_relative_to(personal),'Do not use the personal edition directory')
    need(not k.ROOT.is_relative_to(source),'Keep KAIROS_HOME outside the source directory')
    need(k.ROOT!=Path.home().resolve() and k.ROOT!=Path('/'),'Choose a dedicated data directory')
    if a.cmd=='setup':
        from setup_console import wizard
        return wizard(k.ROOT)
    prefs=k.ROOT/'studio-settings.json'
    if prefs.is_file():
        runtime.prefs=json.loads(prefs.read_text())
        need(isinstance(runtime.prefs,dict) and type(runtime.prefs.get('port')) is int,'Invalid Studio settings')
    if a.cmd=='start':
        need(k.FILE.is_file(),'Run ./synedria setup first')
        a.cmd='serve'
        a.live=runtime.prefs.get('startup')=='live'
        if a.live:
            need(sys.stdin.isatty() and input('正式模式可能外送資料與計費。輸入 LIVE 啟動 › ')=='LIVE','Cancelled')
    if hasattr(a,'project'):need(re.fullmatch(r'[A-Za-z0-9_一-鿿-]{1,48}',a.project),'Invalid project name')
    runtime.mode='live' if getattr(a,'live',False) else 'demo'
    runtime.notify=getattr(a,'line',False)
    runtime.room=getattr(a,'openab',False)
    runtime.port=getattr(a,'port',None)
    if runtime.port is None:runtime.port=runtime.prefs.get('port',8891)
    need(1024<=runtime.port<=65535 and runtime.port not in (8787,8790),'Invalid Studio port')
    need(os.getenv('SYNEDRIA_LOCAL_ONLY','0') in ('0','1'),'SYNEDRIA_LOCAL_ONLY must be 0 or 1')
    if runtime.local_only:
        need(not runtime.notify and not runtime.room,'Local-only mode disables LINE and OpenAB')
    if runtime.notify or runtime.room:need(runtime.mode=='live','External connectors require --live')
    if a.cmd=='acceptance':return __import__('acceptance').acceptance(a.live)
    if a.cmd in ('seal','unseal'):return print(vault.portable(a.cmd,a.args))
    if a.cmd=='init':return fresh(a.project)
    if a.cmd=='restore':
        src=Path(a.snapshot).expanduser().resolve()
        vault.inspect(src)
        with contextlib.closing(sqlite3.connect((src/'kairos.db').as_uri()+'?mode=ro',uri=True)) as c:
            need(c.execute('select 1 from projects where name=?',(a.project,)).fetchone(),'Unknown project')
            vault.ready(c)
        vault.restore(src)
        return configure(a.project)
    if a.cmd=='demo' and not k.FILE.exists():fresh(a.project)
    need(k.FILE.exists() and (k.ROOT/'project').is_file(),'Run ./synedria setup first')
    e.P=(k.ROOT/'project').read_text().strip()
    if a.cmd in ('discord','discord-setup'):
        need(not runtime.local_only,'Local-only mode disables Discord')
        import discord_council as dc
        if a.cmd=='discord-setup':
            with line.lock('.line46.lock'):return dc.configure()
        need(os.environ.get('KAIROS_CONTAINER')!='1','Use a dedicated host for Discord')
    if a.cmd=='member':return print(__import__('observatory').member(e.P,a.name,a.role))
    if a.cmd in ('mcp','reviews'):
        import followup
        if a.cmd=='mcp':return followup.serve(e.P,a.details)
        return print(e.dump(followup.read(e.P,a.details)))
    if a.cmd in ('service','health','backup-auto','muse'):
        import operations
        if a.cmd=='health':return operations.health()
        return {'service':operations.service,'backup-auto':operations.exports,'muse':operations.muse}[a.cmd](a.args)
    if a.cmd=='soak':return __import__('acceptance').soak(a.hours,runtime.port)
    if a.cmd=='token' or a.cmd=='rotate':return print(studio.token(a.cmd=='rotate'))
    if a.cmd=='link-line':return link()
    if a.cmd=='agent':return roster.manage(a.args)
    if a.cmd=='channel':return __import__('channels').configure(a.args[0],a.args[1:]==['remove'])
    if a.cmd=='upgrade-cases':
        with line.lock('.line46.lock'),e.db() as c:
            if c.execute('pragma user_version').fetchone()==(6,):return print('Schema 6 already enabled')
            backup=vault.snapshot()
            print('Schema 5 recovery point',backup)
            with line.lock('.chair.lock'):
                __import__('incidents').migrate(c,vault.inspect(backup)['digest'])
            return print('Schema 6 ready')
    if a.cmd=='snapshot':return print(vault.snapshot())
    if a.cmd=='drill':return print(vault.rehearse(Path(a.args[0]).expanduser(),e.P))
    if a.cmd=='report':return manager.report(a.args[0])
    if a.cmd=='compare':return print(__import__('compare').build(a.args))
    with e.db() as c:
        uid=owner(c)
        if a.cmd=='status':
            from setup_ui import signature
            print(signature())
            k.verify(c)
            print('Project',e.P,'•',k.ROOT)
            print('Assistant',runtime.prefs.get('assistant','Synedria'),'• start',runtime.prefs.get('startup','demo'))
            print('Studio port',runtime.port,manager.port(runtime.port))
            print('Available CLI',[n for n,b in roster.CLI.items() if shutil.which(b)])
            print('Jobs',c.execute("select case when state='unknown' and json_extract(result,'$.blocked') then 'blocked' else state end,count(*) from jobs where project=? and mode='line46' group by 1",(e.P,)).fetchall())
            return
        if a.cmd=='search':return print(e.dump(extension.search(c,e.P,' '.join(a.args))))
        if a.cmd=='ingest':
            with line.lock('.chair.lock'):return print('Review candidates in Studio',extension.ingest(c,e.P,a.args[0]))
        if a.cmd=='recover':
            e.local_uid=uid
            return manager.recover(a.sid)
        need(not c.execute("select 1 from jobs where state='queued' and mode='line46' and json_extract(result,'$.cfg.runtime.mode') IS NOT ?",(runtime.mode,)).fetchone(),'Queued tasks from another mode')
    if runtime.room:k.preflight(set())
    if runtime.notify:
        cfg=manager.config()
        need(cfg['uid']==uid,'LINE owner mismatch')
        return line.loop(cfg['secret'],cfg['token'],uid,True)
    if os.environ.get('KAIROS_CONTAINER')=='1':runtime.bind='0.0.0.0'
    if sys.stdout.isatty():
        from setup_ui import signature
        print(signature())
        print('Private Studio token · use synedria token in a separate terminal. Keep it private.')
    if a.cmd=='discord':
        runtime.discord_enabled=True
        print('Discord Council ·',runtime.mode,'· Discord receives meeting content. Waiting for Nyx login.',flush=True)
    return local(uid,dc.service(uid,a.register) if a.cmd=="discord" else None)

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,sqlite3.Error,IndexError) as exc:sys.exit('Synedria: '+str(exc))
