#!/usr/bin/env python3
"""macOS per-user LaunchAgents. No token in arguments, environment or plist."""
import contextlib,fcntl,getpass,json,os,plistlib,re,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
import engine as e, line046 as line, kairos046 as k, roster, gateway040 as g
from gateway040 import need
HOME=Path.home()
BASE=Path(__file__).resolve().parent
CFG=__import__('runtime').private
CREDS=CFG/'line.json'
AGENTS=HOME/'Library/LaunchAgents'
LOG=k.ROOT/'logs'
DOMAIN=f'gui/{os.getuid()}'
SB=k.ROOT/'tools/bin/openab-sb'
TOML=k.ROOT/'config/openab-sb.toml'
LABEL='local.kairos.v200.'
SERVICES=['room','line','tunnel']
def port(p):
    try:
        with socket.create_connection(('127.0.0.1',p),timeout=.6):return True
    except OSError:return False
def mac():need(sys.platform=='darwin','常駐管理限 macOS 登入桌面使用')
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:f.write(value)
    os.replace(f.name,path)
def config():
    need(CREDS.is_file() and not CREDS.is_symlink() and CREDS.stat().st_uid==os.getuid() and not CREDS.stat().st_mode&0o077,'請先 setup 或檢查憑證檔權限 600')
    return json.loads(CREDS.read_text())
def credentials():
    need(sys.stdin.isatty(),'請用 Mac Terminal')
    print('Basic settings（基本設定）')
    secret=getpass.getpass('1/3 Channel secret > ').strip()
    uid=getpass.getpass('2/3 Your user ID > ').strip()
    need(re.fullmatch('U[0-9a-fA-F]{32}',uid),'請檢查 Your user ID')
    print('Messaging API')
    token=getpass.getpass('3/3 Channel access token > ').strip()
    need(secret and token and re.fullmatch('U[0-9a-fA-F]{32}',uid),'請重新核對三項設定')
    return secret,token,uid

def foreground(live):
    need(not port(8787),'8787 使用中，請先停止舊 Bot')
    need(roomok(),'請先啟動 OpenAB Room 8790')
    secret,token,uid=credentials()
    with e.db() as c:
        if not c.execute("select 1 from identities where channel='line'").fetchone():
            need(input('首次使用將綁定本人 LINE ID，輸入 BIND > ')=='BIND','取消')
            g.identity(c,'line',uid,True)
        g.owner(c,'line',uid)
    line.loop(secret,token,uid,live)

def setup():
    need(sys.stdin.isatty(),'請用 Mac Terminal')
    print('輸入值不回顯。憑證以本機純文字 600 保存在',CREDS,'僅綁定已驗證的本人 LINE ID。')
    secret,token,uid=credentials()
    tunnel=input('已有本機管理的固定 Tunnel 可填名稱或 UUID。沿用目前 Tunnel 請直接 Enter > ').strip()
    need(not tunnel or re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]{0,100}',tunnel),'Tunnel 名稱不符')
    if tunnel:need(shutil.which('cloudflared'),'找不到 cloudflared')
    need(input('確認儲存憑證及綁定本人，輸入 BIND > ')=='BIND','取消')
    with line.lock('.line46.lock'),line.lock('.chair.lock'),e.db() as c:
        if CREDS.exists():need(config()['uid']==uid,'不支援直接更換 owner')
        need(not c.execute("select 1 from identities where channel='line' and active=1 and account<>?",(uid,)).fetchone(),'已有其他本人帳號，需先核對')
        g.identity(c,'line',uid,True)
        save(CREDS,e.dump(dict(secret=secret,token=token,uid=uid,tunnel=tunnel)).encode())
    print('設定完成。預演請執行 ~/Kairos/kairos start')
def ctl(*args):
    return subprocess.run(['/bin/launchctl',*args],capture_output=True)
def active(name):return sys.platform=='darwin' and ctl('print',DOMAIN+'/'+LABEL+name).returncode==0
def plist(name,args,cwd):
    env=dict(PATH=os.environ['PATH'],HOME=str(HOME),LANG='en_US.UTF-8',PYTHONUNBUFFERED='1')
    return dict(Label=LABEL+name,ProgramArguments=list(map(str,args)),WorkingDirectory=str(cwd),EnvironmentVariables=env,
        RunAtLoad=True,KeepAlive=True,ThrottleInterval=15,Umask=63,
        StandardOutPath=str(LOG/(name+'046.log')),StandardErrorPath=str(LOG/(name+'046.err')))
def run_service(name,args,cwd):
    path=AGENTS/(LABEL+name+'.plist')
    spec=plist(name,args,cwd)
    if active(name):
        need(path.exists() and plistlib.loads(path.read_bytes())['ProgramArguments']==spec['ProgramArguments'],'服務模式不同，請使用 restart')
        return
    save(path,plistlib.dumps(spec))
    if ctl('bootstrap',DOMAIN,str(path)).returncode:
        path.unlink(missing_ok=True)
        raise ValueError('launchctl 無法啟動 '+name+'，請檢查登入桌面與背景項目權限')
def ready(fn,desc):
    for _ in range(35):
        if fn():return
        time.sleep(.4)
    raise ValueError(desc+' 尚未就緒，請查 ~/Kairos/logs/ 下的 046.err')
def roomok():
    try:
        key=(k.ROOT/'config/secrets-room.key').read_text().strip()
        return bool(key and isinstance(k.room(key).get('messages'),list))
    except Exception:return False
def start(live):
    mac()
    cfg=config()
    LOG.mkdir(exist_ok=True,mode=0o700)
    with e.db() as c:g.owner(c,'line',cfg['uid'])
    need(not port(8787) or active('line'),'8787 已占用。請先停止舊 LINE Bot，保留 Tunnel')
    need(not port(8791) or active('line'),'8791 已占用')
    if not port(8790):
        need(SB.is_file() and TOML.is_file(),'找不到 openab-sb 或設定')
        need(subprocess.run([SB,'check','-c',TOML],cwd=k.ROOT,capture_output=True).returncode==0,'OpenAB 設定檢查未通過')
        run_service('room',[SB,'serve','-c',TOML],k.ROOT)
    ready(roomok,'Room 8790 或密鑰')
    if live:print('每場執行前將檢查該場使用的 CLI 和登入狀態。')
    run_service('line',[sys.executable,'-B',BASE/'manager.py','_serve']+(['--live'] if live else []),k.ROOT)
    ready(lambda:port(8787) and port(8791),'LINE 8787 / Studio 8791')
    if cfg['tunnel']:
        binary=shutil.which('cloudflared')
        need(binary,'找不到 cloudflared')
        run_service('tunnel',[binary,'tunnel','run',cfg['tunnel']],HOME)
    else:print('沿用外部 Tunnel，請保留原視窗。LINE 端請傳「狀態」驗證。')
    status()
def stop():
    mac()
    with line.lock('.chair.lock'):
        for name in SERVICES[::-1]:
            if active(name):
                need(ctl('bootout',DOMAIN+'/'+LABEL+name).returncode==0,'停止失敗 '+name)
            (AGENTS/(LABEL+name+'.plist')).unlink(missing_ok=True)
    print('已停止本版管理的服務，外部服務未動。')
def status():
    print('Synedria Community Edition v1.0.0-beta.7 · Room 8790', 'PASS' if roomok() else '不可讀','· LINE 8787','LISTEN' if port(8787) else '未監聽')
    for name in SERVICES:
        path=AGENTS/(LABEL+name+'.plist')
        mode=''
        if name=='line' and path.exists():mode='真實' if '--live' in plistlib.loads(path.read_bytes())['ProgramArguments'] else '預演'
        print(name,'launchd 已載入' if active(name) else '未由本版管理',mode)
    print('Studio 8791','LISTEN' if port(8791) else '未監聽')
    print('外部 Webhook 可達性需由 LINE Verify 確認。')
    print('本機 Agent 執行檔（無模型呼叫）')
    for agent in roster.read().values():
        if agent['line'] and agent['enabled']:
            adapter=agent['adapter']
            print(agent['name'],('找到' if shutil.which(roster.CLI[adapter]) else '缺少 CLI') if adapter in roster.CLI else '相容 API 待驗')
    with e.db() as c:
        print('Schema',c.execute('pragma user_version').fetchone()[0],'PASS')
        for sid,state,raw in c.execute("select id,state,result from jobs where mode='line46' order by rowid desc limit 5"):
            print(sid,state,json.loads(raw)['status'])
        print('待送或待處理通知',c.execute("select count(*) from outbox o join jobs j on j.id=o.job where j.mode='line46' and o.state='pending'").fetchone()[0])
def recover(sid):
    uid=getattr(e,'local_uid',None) or (config()['uid'] if CREDS.exists() else getpass.getpass('已綁定的 Your user ID > ').strip())
    with line.lock('.chair.lock'),e.db() as c:
        owner=g.owner(c,__import__('runtime').identity(uid),uid)
        row=c.execute("select topic,result from jobs where id=? and mode='line46' and identity_id=? and state='unknown'",(sid,owner)).fetchone()
        need(row,'僅能恢復本人 unknown 任務。中斷後請先啟動真實服務以標記任務。')
        topic,raw=row
        data=json.loads(raw)
        need(not data.get('blocked'),'已阻擋，請在 Studio 結案')
        need('shared_ids' in data['cfg'],'舊版本任務請以原版本檢視，勿自動重送')
        print(sid,k.clean(topic),data['status'],roster.details(data['cfg']))
        cur=k.current(c,sid)
        risk=False
        if cur:
            cfg,h=cur
            k.council.audit(cfg,h)
            risk=any(t['state'] in ('unknown','calling') for t in cfg.get('trace',{}).values()) or (not h[-1][3] and data.get('publishing')==h[-1][0])
        word='RETRY' if risk else 'GO'
        if risk:print('結果不明，重送可能重複扣款或重複寫 Room。')
        need(input('沿用原同意內容，後續可能計費。輸入 '+word+' > ')==word,'取消')
        data['confirmed']=time.time()
        with g.transaction(c):
            need(c.execute("update jobs set state='calling',result=? where state='unknown' and id=?",(e.dump(data),sid)).rowcount==1,'任務已變動')
            c.execute("update call_intent set state='calling' where job=?",(sid,))
        print('已完成，待正式服務推播' if e.execute(c,uid,sid,risk) else '仍未完成，請查 status')
def report(sid):
    need(re.fullmatch('[a-f0-9]{16}',sid),'請提供會議 ID')
    with e.db() as c:
        rows=c.execute('select who,body from lab_v1 join meetings using(sid) where sid=? and project=? order by seq',(sid,e.P)).fetchall()
    need(rows,'找不到會議')
    target=k.ROOT/'artifacts'/'reports'/(sid+'-'+str(time.time_ns())+'.txt')
    save(target,('Synedria · '+e.P+' · '+sid+'\n\n'+'\n\n'.join(a+'\n'+b for a,b in rows)).encode())
    print(target)
def main():
    os.umask(0o077)
    cmd,*args=sys.argv[1:] or ['status']
    if cmd=='compare':
        import compare
        print(compare.build(args));return
    if cmd=='provider' and len(args)==1:
        name=roster.ident(args[0])
        need(sys.stdin.isatty(),'請在 Mac 執行')
        p=roster.read().get(name)
        if not p:
            url=input('完整 HTTPS chat/completions 網址 > ').strip()
            p=roster.validate(dict(name=name,adapter='chat',endpoint=url,model=input('可用的模型 ID > ').strip(),role='中文長文比對與知識分析',personality='對照原文，標出段落、矛盾、未知事項和反例。',enabled=False,line=False))
        need(p['adapter']=='chat' and p['endpoint'].startswith('https://'),'只支援 HTTPS chat 供應商')
        print('請確認服務端點',p['endpoint'],'金鑰將以 600 本機純文字保存')
        key=getpass.getpass('API key > ').strip()
        need(key and input('輸入 SAVE > ')=='SAVE','取消')
        with line.lock('.chair.lock'):
            if name not in roster.read():roster.save(p,True)
            save(roster.provider_file(name),e.dump(dict(endpoint=p['endpoint'],key=key)).encode())
        print('完成。新成員預設停用，請在 Studio 確認後開啟。')
        return
    if cmd=='studio':
        import studio
        need(sys.stdout.isatty(),'只可在本人 Terminal 顯示登入碼')
        print('http://127.0.0.1:8791 · 保密，勿貼至聊天或截圖',studio.token(args==['rotate']))
        return
    if cmd=='channel' and args:
        import channels
        return channels.configure(args[0],args[1:]==['remove'])
    if cmd=='snapshot':
        import vault
        print(vault.snapshot());return
    if cmd=='drill' and len(args)==1:
        import vault
        print(vault.inspect(Path(args[0]).expanduser()));return
    if cmd in ('_serve','start','restart','foreground'):
        need(args in ([],['--live']),'只支援 --live')
        if cmd=='foreground':return foreground(bool(args))
        if cmd=='_serve':
            cfg=config()
            return line.loop(cfg['secret'],cfg['token'],cfg['uid'],bool(args))
        if cmd=='restart':
            owned=active('room')
            stop()
            ready(lambda:not port(8787) and not port(8791) and (not owned or not port(8790)),'等待舊服務釋放連接埠')
        return start(bool(args))
    if cmd in ('recover','report') and len(args)==1:return globals()[cmd](args[0])
    if cmd in ('setup','stop','status') and not args:return globals()[cmd]()
    sys.exit('studio [rotate] | snapshot | drill PATH | compare IDs | provider NAME | channel NAME [remove] | foreground [--live] | setup | start [--live] | status | restart [--live] | stop | recover ID | report ID')
if __name__=='__main__':
    try:main()
    except BlockingIOError:sys.exit('服務或會議執行中，待完成後再試。')
    except KeyboardInterrupt:sys.exit('已中斷')
    except ValueError as ex:sys.exit(str(ex))
    except Exception as ex:sys.exit('停止 · '+type(ex).__name__+'，請檢查服務、權限或資料庫。')
