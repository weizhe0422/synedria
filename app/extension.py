"""Trusted local extensions. No execution paths come from API requests."""
import json,re,subprocess,sys,tempfile,os,hashlib
from pathlib import Path
import runtime
from gateway040 import need

def path(name):
    need(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,30}',name),'Invalid plugin ID')
    p=runtime.private/'plugins'/(name+'.py')
    need(p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and not p.stat().st_mode&0o022,'Install a trusted, owner-controlled provider')
    return p

def invoke(profile,prompt):
    name=profile['model']
    req={'protocol':1,'agent':profile['name'],'prompt':prompt}
    env={k:v for k,v in os.environ.items() if k in ('PATH','LANG','KAIROS_PLUGIN_'+name.upper()+'_KEY')}
    with tempfile.TemporaryDirectory() as d:
        res=subprocess.run([sys.executable,'-I',str(path(name))],cwd=d,input=json.dumps(req).encode(),capture_output=True,timeout=240,env=env)
    need(not res.returncode and len(res.stdout)<131072,'Plugin failed')
    obj=json.loads(res.stdout)
    text=obj.get('text')
    need(obj.get('protocol')==1 and isinstance(text,str) and 0<len(text.strip())<=20000 and all(c.isprintable() or c in '\n\t' for c in text),'Invalid plugin output')
    return text.strip()

def skills(cfg):
    if runtime.mode=='legacy':return
    for s in cfg['steps']:
        file=runtime.root/'skills'/(s['who']+'.txt')
        if file.is_file():
            text=file.read_text().strip()
            need(0<len(text)<=360,'Skill must contain 1–360 characters')
            cfg.setdefault('skills',{})[s['who']]=text
            s['task']+=' 本席技能（只可建議，禁止執行）：'+text

def simulate(cfg,i,info):
    s=cfg['steps'][i]
    if info.get('output_language')=='en' and cfg['mode']!='team':
        if i==len(cfg['steps'])-1:
            return 'Conclusion: Offline demo (離線示範) only. No model ran.\nDisagreement: Keep alternative hypotheses.\nNext step: Check the evidence.'
        return 'Offline demo. Check assumptions against the observed evidence.'
    if s['label']=='拆解':
        return json.dumps({p['who']:'提出一項可測試的假設與驗收條件' for p in cfg['steps'] if p['label']=='執行子任務'},ensure_ascii=False)
    if i==len(cfg['steps'])-1:
        text='結論：這是離線示範，沒有模型分析。\n分歧：保留各席的不同假設。\n下一步：核對原題與可用證據。'
        if cfg['mode']=='team':text+='\n'+'\n'.join('## '+x+'\n示範內容，未實測。' for x in ['目標與範圍','完整交付','驗收與證據','風險與缺口','下一步','決策草案'])
        return text
    return '離線示範 · '+s['label']+'\n'+['先列出已知條件與尚待確認的限制。','固定輸入，設計能重現的對照試驗。','確認使用者的觀察是否等於系統量測。','提出能推翻原假設的反例。'][i%4]

def verify(history,memo):
    byid={m['id']:m['content'] for m in memo}
    return [dict(seq=seq,id=int(n),quote=q,matched=len(q)>=8 and q in byid.get(int(n),''))
        for seq,_,body,_ in history[1:] for n,q in re.findall(r'\[M(\d{1,12})\]\s*「([^」]*)」',body)]

def ingest(c,project,file):
    import kairos046 as k,gateway040 as g
    p=Path(file)
    need(p.stat().st_size<=64000,'Max 64 KB')
    text=p.read_text(encoding='utf-8').strip()
    need(text and k.clean(text)==text,'Expected printable UTF-8')
    digest=hashlib.sha256(text.encode()).hexdigest()[:20]
    with g.transaction(c):
        for n,start in enumerate(range(0,len(text),540)):
            body=text[start:start+540].strip()
            key=f'kb.{digest}.{n}'
            if body and not c.execute('select 1 from memories where project=? and fact_key=?',(project,key)).fetchone():
                k.propose(c,project,'project',key,body,None)
    return digest

def search(c,project,q):
    import knowledge,sqlite3
    rows=c.execute("""select id,fact_key,content from memories where project=? and status='approved' and scope='project'
            and (valid_until is null or valid_until>date('now'))""",(project,)).fetchall()
    tokens=re.findall(r'[\w]+',q)[:10]
    if not tokens:return []
    index=sqlite3.connect(':memory:')
    try:
        try:
            index.execute("create virtual table docs using fts5(body, tokenize='trigram')")
            index.executemany('insert into docs(rowid,body) values (?,?)',[(i,k+' '+b) for i,k,b in rows])
            found=[i for i, in index.execute('select rowid from docs where docs match ? order by rank limit 20',(' OR '.join('"'+t+'"' for t in tokens if len(t)>2),))] if any(len(t)>2 for t in tokens) else []
        except sqlite3.OperationalError:found=[]
        byid={i:dict(id=i,key=k,content=b) for i,k,b in rows}
        return [byid[i] for i in dict.fromkeys(found+[i for i,k,b in rows if any(t.casefold() in (k+' '+b).casefold() for t in tokens)])][:20]
    finally:index.close()

def templates():
    custom=runtime.root/'teams.json'
    file=custom if custom.is_file() else Path(__file__).with_name('teams.json')
    items=json.loads(file.read_text())
    need(isinstance(items,list) and len(items)<=24,'Invalid teams.json')
    for t in items:
        need(isinstance(t,dict) and set(t)=={'name','brief','mode','agents'} and all(isinstance(t[k],str) and len(t[k])<=200 for k in ('name','brief','mode')),'Invalid team fields')
        need(t['mode'] in ('快議','盲評','分工','圓桌','辯論') and isinstance(t['agents'],list) and 2<=len(t['agents'])<=8 and len(set(t['agents']))==len(t['agents']),'Invalid team')
        for n in t['agents']:need(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,30}',n),'Invalid agent')
    return items

def digest(name):
    return hashlib.sha256(path(name).read_bytes()).hexdigest()
