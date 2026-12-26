"""Portable, verified, secret-free configuration bundle with private meeting data."""
import contextlib,hashlib,os,json,sqlite3,time,tempfile,shutil,threading
from pathlib import Path
import kairos046 as k,roster,engine as e,line046 as line
from gateway040 import need

def folder():return k.OUT/'vault'
def sha(b):return hashlib.sha256(b).hexdigest()
def inspect(path):
    meta=json.loads((path/'manifest.json').read_text())
    need(meta['schema'] in (5,6) and k.inspect_copy(path/'kairos.db')==meta['digest'],'快照核對失敗')
    people=roster.read(path/'agents')
    need(meta['agents']==sha(json.dumps(people,sort_keys=True).encode()),'成員設定已變動')
    return meta
def ready(c):
    need(not c.execute("select 1 from jobs where state='calling' or (state='queued' and mode!='draft46')").fetchone(),'仍有工作，請先排空')
def snapshot(auto=False):
    out=folder()
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    with line.lock('.chair.lock'),e.db() as c,tempfile.TemporaryDirectory(dir=out) as t:
        p=Path(t)/'snapshot'
        (p/'agents').mkdir(parents=True)
        with contextlib.closing(sqlite3.connect(p/'kairos.db')) as target:
            c.backup(target)
            ready(target)
            sig=k.verify(target)
            version=target.execute("pragma user_version").fetchone()[0]
            counts=target.execute('select count(*) from meetings').fetchone()[0]
        people=roster.read()
        for n,v in people.items():(p/'agents'/(n+'.json')).write_text(e.dump(v))
        meta=dict(schema=version,digest=sig,meetings=counts,created=int(time.time()),agents=sha(json.dumps(people,sort_keys=True).encode()))
        (p/'manifest.json').write_text(e.dump(meta))
        inspect(p)
        dest=out/(('auto-' if auto else 'manual-')+str(time.time_ns()))
        os.rename(p,dest)
        if auto:
            for d in sorted(out.glob('auto-*'))[:-48]:
                if d.name[5:].isdigit() and (d/'manifest.json').is_file() and not d.is_symlink():shutil.rmtree(d)
        return dest
def latest():
    return sorted([p for p in folder().glob('*-*') if (p/'manifest.json').is_file()],key=lambda p:p.stat().st_mtime,reverse=True)
def scheduled(stop):
    while not stop.is_set():
        try:
            if not any(time.time()-d.stat().st_mtime<3600 for d in latest()):snapshot(True)
            sync_export()
        except Exception as exc:print('備份未完成',type(exc).__name__,flush=True)
        stop.wait(120)
def restore(src):
    src=Path(src).expanduser().resolve()
    meta=inspect(src)
    print('核對備份',meta,'此快照可能落後現行決策。還原後請至 Studio 核對時間，確認前會議自動記憶注入暫停。')
    need(input('空白目標還原，輸入 RESTORE > ')=='RESTORE','取消')
    k.DB.mkdir(parents=True,exist_ok=True)
    roster.DIR.parent.mkdir(parents=True,exist_ok=True)
    with line.lock('.line46.lock'),line.lock('.chair.lock'),tempfile.TemporaryDirectory(dir=k.DB) as d:
        need(not k.FILE.exists() and not list(k.DB.glob('kairos.db-*')) and not roster.DIR.exists(),'目標已有資料庫或 agents，不覆寫')
        stage=Path(d)/'stage'
        (stage/'agents').mkdir(parents=True)
        for f in ['manifest.json','kairos.db']:shutil.copyfile(src/f,stage/f)
        for n,v in roster.read(src/'agents').items():(stage/'agents'/(n+'.json')).write_text(e.dump(v))
        need(inspect(stage)==meta,'來源已變動')
        with contextlib.closing(sqlite3.connect(stage/'kairos.db')) as c:ready(c)
        import manager
        manager.save(k.DB/'restore-notice.json',e.dump(dict(created=meta['created'],digest=meta['digest'])).encode())
        os.link(stage/'kairos.db',k.FILE)
        try:os.rename(stage/'agents',roster.DIR)
        except Exception:
            k.FILE.unlink()
            raise
    print('RESTORE PASS · 將舊機維持停寫，新機請先以預演確認帳號與通知')

# Portable encrypted export of a verified snapshot. No automatic deletion of originals.
def protect(data,password,decrypt=False):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        from cryptography.exceptions import InvalidTag
    except ImportError:
        raise ValueError('Install cryptography in the launcher Python environment')
    need(len(password)>=14,'Use at least 14 characters')
    magic=b'SYN24\x01'
    if decrypt:need(data.startswith(magic) and len(data)>=50,'Unknown archive')
    header=data[:34] if decrypt else magic+os.urandom(28)
    key=Scrypt(salt=header[6:22],length=32,n=2**16,r=8,p=1).derive(password.encode())
    cipher=AESGCM(key)
    try:
        if decrypt:return cipher.decrypt(header[22:],data[34:],header)
        return header+cipher.encrypt(header[22:],data,header)
    except InvalidTag:raise ValueError('Wrong passphrase or modified archive') from None

def transfer(mode,source,destination,password):
    import io,zipfile,re
    src=Path(source).expanduser()
    dst=Path(destination).expanduser()
    need(not dst.exists() and not dst.is_symlink(),'Choose an unused destination')
    if mode=='seal':
        inspect(src)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for path in [src/'manifest.json',src/'kairos.db',*(src/'agents').glob('*.json')]:
                need(not path.is_symlink() and buf.tell()+path.stat().st_size<256*1024**2,'Invalid or oversized snapshot')
                z.write(path,str(path.relative_to(src)))
        sealed=protect(buf.getvalue(),password)
        with dst.open('xb') as f:f.write(sealed)
        return dst
    need(mode=='unseal' and src.stat().st_size<=257*1024**2,'Invalid or oversized archive')
    raw=protect(src.read_bytes(),password,True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp,zipfile.ZipFile(io.BytesIO(raw)) as z:
        root=Path(tmp)/'copy'
        (root/'agents').mkdir(parents=True)
        for item in z.infolist():
            name=item.filename
            need(item.compress_type==zipfile.ZIP_STORED and re.fullmatch(r'kairos\.db|manifest\.json|agents/[^/\\]+\.json',name),'Unexpected entry')
            with (root/name).open('xb') as f:f.write(z.read(item))
        inspect(root)
        root.rename(dst)
    return dst

def portable(mode,args):
    from getpass import getpass
    import sys
    need(len(args)==2 and sys.stdin.isatty(),'Use seal or unseal SOURCE NEW_DEST in a terminal')
    pw=getpass('Snapshot passphrase: ')
    if mode=='seal':need(pw==getpass('Repeat passphrase: '),'Mismatch')
    return transfer(mode,*args,pw)


def export_enabled():
    return (k.ROOT/'private/auto-export.json').is_file()


def encrypted_copy(src,settings):
    key = Path(settings['key'])
    dest = Path(settings['destination'])
    need(key.is_file() and not key.is_symlink() and key.stat().st_uid==os.getuid()
         and not key.stat().st_mode&0o077 and key.stat().st_size<=4096,'Use an owner-only password file')
    need(dest.is_dir() and dest.resolve()==dest,'Backup destination unavailable')
    password = key.read_text().rstrip('\r\n')
    target = dest/('synedria-'+src.name+'.syn')
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        staged = Path(tmp)/'sealed'
        transfer('seal',src,staged,password)
        protect(staged.read_bytes(),password,True)
        with staged.open('rb') as f:os.fsync(f.fileno())
        os.link(staged,target)
    return target


def sync_export():
    if not export_enabled():return
    settings = json.loads((k.ROOT/'private/auto-export.json').read_text())
    src = latest()[0]
    target = Path(settings['destination'])/('synedria-'+src.name+'.syn')
    if not target.exists():encrypted_copy(src,settings)
