"""Data-only profiles. No shell commands or secrets are stored in these files."""
from pathlib import Path
import os, re, json, tempfile, shutil, http.client, urllib.parse, argparse, fcntl, time
import runtime
DIR=runtime.root/'config/agents'
DEFAULTS=Path(__file__).resolve().parent/'defaults'
CLI={'Claude':'claude','Codex':'codex','Gemini':'agy','Grok':'grok'}
ADAPTERS=(*CLI,'chat','plugin')
FIELDS=('name','adapter','model','role','personality','enabled','line','endpoint')
DEFAULT='Claude,Codex,Gemini,Grok'
def need(value,msg):
    if not value:raise ValueError(msg)

def ident(s):
    need(isinstance(s,str) and re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,30}',s) and s.lower() not in ('user','system','assistant','project','global','all','tool'),'名稱限英文開頭、英數與底線，不能使用保留字')
    return s

def endpoint(url):
    u=urllib.parse.urlsplit(url)
    need(u.scheme=='https' or (u.scheme=='http' and u.hostname=='127.0.0.1'),'API 只用 HTTPS 或本機 127.0.0.1')
    need(u.hostname and not u.username and not u.password and '@' not in url and not u.query and not u.fragment and re.fullmatch(r'[A-Za-z0-9.-]+(:[0-9]+)?',u.netloc) and re.fullmatch(r'/[A-Za-z0-9_./-]*chat/completions',u.path),'填寫完整 chat/completions 網址，禁止攜帶金鑰或查詢參數')
    return u

def validate(p):
    need(isinstance(p,dict) and set(p)==set(FIELDS),'Agent 設定欄位不符')
    name=ident(p['name'])
    for key in FIELDS:
        if key in ('enabled','line'):need(type(p[key]) is bool,'enabled / line 必須是布林值')
        else:need(isinstance(p[key],str) and all(x.isprintable() for x in p[key]),'設定限單行純文字')
    a=p['adapter']
    need(a in ADAPTERS,'未知模型介面')
    for reserved in CLI:
        if name.lower()==reserved.lower():need(name==a==reserved,'內建 ID 不可更換後端，請另建 Agent')
    for key,size in [('role',80),('personality',500)]:
        need(0<len(p[key].strip())<=size and len(p[key])<=size,'角色 1–80 字，個性 1–500 字')
    if a in ('Gemini','chat','plugin'):
        need(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,120}',p['model']),'請指定有效模型 ID')
    else:need(not p['model'],'此 CLI 沿用預設模型')
    if a=='chat':endpoint(p['endpoint'])
    else:need(p['endpoint']=='','CLI 不接受網址')
    return p

def unique(items):
    obj={}
    for key,val in items:
        need(key not in obj,'JSON 重複欄位')
        obj[key]=val
    return obj

def read(folder=None):
    base=folder or DIR
    result={}
    for f in sorted(base.glob('*.json')):
        need(not f.is_symlink() and f.stat().st_size<16384,'設定檔異常')
        try:p=validate(json.loads(f.read_text(encoding='utf-8'),object_pairs_hook=unique))
        except ValueError as err:raise ValueError(f'{f.name} {err}') from None
        need(f.stem==p['name'] and f.stem.lower() not in {s.lower() for s in result},'檔名不符或 Agent 名稱重複')
        result[f.stem]=p
    need(result,'尚未安裝 Agent 設定')
    return result

def save(p,create):
    validate(p)
    DIR.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (DIR/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        target=DIR/(p['name']+'.json')
        need(not target.is_symlink(),'不接受符號連結')
        if create:need(not any(f.stem.lower()==p['name'].lower() for f in DIR.glob('*.json')),'同名 Agent 已存在')
        else:
            need(target.is_file(),'無此 Agent')
            dest=DIR/'history'
            dest.mkdir(exist_ok=True,mode=0o700)
            shutil.copyfile(target,dest/(target.stem+'-'+str(time.time_ns())+'.json'))
        with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=DIR,delete=False) as tmp:
            json.dump(p,tmp,ensure_ascii=False,indent=2)
            tmp.write('\n')
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name,target)
    print('已儲存',target)

def label(p):
    return p['adapter']+('/'+p['model'] if p['model'] else '')+(' '+p['endpoint'] if p['endpoint'] else '')

def describe(p):
    return f"{p['name']} · {p['role']} · {label(p)} · "+('啟用' if p['enabled'] else '停用')+(' · Studio + IM' if p['line'] else ' · 僅本機')

def manage(args):
    if not args:return menu()
    ap=argparse.ArgumentParser(description='編輯個性或新增成員，只改本機設定')
    ap.add_argument('action',choices=['list','show','add','edit','enable','disable','check'])
    ap.add_argument('name',nargs='?')
    ap.add_argument('--from',dest='base')
    for key in ('adapter','model','role','personality','endpoint'):ap.add_argument('--'+key)
    ap.add_argument('--line',choices=('on','off'))
    a=ap.parse_args(args)
    allp=read()
    if a.action in ('list','check'):
        for p in allp.values():
            print(describe(p))
            if a.action=='check':print('  ',availability(p))
        print('設定目錄',DIR)
        return
    n=ident(a.name)
    new=a.action=='add'
    if new:
        need(not a.base or a.base in allp,'無此範本')
        p=dict(allp[a.base]) if a.base else dict(adapter=a.adapter or 'Grok',role='',personality='',model='',endpoint='')
        p.update(name=n,enabled=True,line=False)
    else:
        need(n in allp,'無此 Agent')
        p=dict(allp[n])
    if a.action=='edit':need(a.adapter is None and a.endpoint is None,'更換供應商或網址請新增 Agent，避免既有金鑰傳給其他主機')
    if a.action=='show':print(json.dumps(p,ensure_ascii=False,indent=2));return
    if a.action in ('enable','disable'):p['enabled']=a.action=='enable'
    else:
        if a.adapter and a.adapter!=p['adapter']:p.update(model='',endpoint='',line=False)
        for key in ('adapter','model','endpoint','role','personality'):
            if getattr(a,key) is not None:p[key]=getattr(a,key)
        if a.line:p['line']=a.line=='on'
        if not p['role'] or not p['personality'] or (not new and all(getattr(a,k) is None for k in ('adapter','role','personality','model','endpoint','line'))):
            for key,what in [('role','職責'),('personality','個性與行為')]:
                p[key]=input(f"{what}（Enter 保留 {p[key]}）> ").strip() or p[key]
    save(p,new)
    print(describe(p))

def keyname(p):return 'KAIROS_'+p['name'].upper()+'_KEY'
def provider_file(name):
    return runtime.private/('provider-'+ident(name)+'.json')
def api_token(p):
    path=provider_file(p['name'])
    if not path.exists():return os.getenv(keyname(p),'')
    need(not path.is_symlink() and path.stat().st_mode&0o077==0 and path.stat().st_uid==os.getuid(),'金鑰檔權限錯誤')
    saved=json.loads(path.read_text())
    need(p['endpoint']==saved['endpoint'],'API 端點不符')
    return saved['key']
def availability(p):
    a=p['adapter']
    if a=='plugin':return '本機外掛'
    if a in CLI:return shutil.which(CLI[a]) or '找不到 '+CLI[a]
    return '已設定連線參數' if api_token(p) or endpoint(p['endpoint']).scheme=='http' else '缺少 '+keyname(p)

def chat(p,prompt):
    validate(p)
    u=endpoint(p['endpoint'])
    token=api_token(p)
    headers={'Content-Type':'application/json'}
    if u.scheme=='https':
        need(token,'缺少 '+keyname(p))
        headers['Authorization']='Bearer '+token
    conn=(http.client.HTTPSConnection if u.scheme=='https' else http.client.HTTPConnection)(u.hostname,u.port,timeout=240)
    try:
        import session
        streaming=session.current.get() is not None and os.getenv('SYNEDRIA_STREAM')=='1'
        data=json.dumps(dict(model=p['model'],messages=[dict(role='user',content=prompt)],stream=streaming)).encode()
        conn.request('POST',u.path,data,headers)
        r=conn.getresponse()
        if r.status!=200:
            from reliability import ModelError
            kind={401:'auth',403:'access',408:'timeout',429:'rate-limit',402:'quota'}.get(
                r.status,'provider' if r.status>=500 else 'request')
            raise ModelError(f'模型 API HTTP {r.status}，未重試',kind,r.status,len(prompt),0)
        if streaming and r.getheader('Content-Type','').split(';')[0].strip()=='text/event-stream':
            return session.stream(r)
        obj=json.loads(r.read(2097152))
        __import__('observatory').provider_counts(obj)
        choice=obj['choices'][0]
        need(choice.get('finish_reason') not in ('length','content_filter'),'回覆被截斷')
        text=choice['message']['content']
        need(isinstance(text,str) and text.strip(),'回覆為空')
        return text.strip()
    finally:conn.close()

def compile_plan(mode,members=DEFAULT,host=None,reviewer=None,line=False):
    profiles=read()
    names=[n.strip() for n in members.split(',')]
    need((len(names)==1 if mode=="solo" else 2<=len(names)<=8) and len(set(names))==len(names),'每場 2–8 位不重複成員')
    for n in names:
        need(n in profiles and profiles[n]['enabled'] and (not line or profiles[n]['line']),'成員不存在、未啟用或未開放 LINE')
    host=host or names[0]
    need(host in names,'主持人須在名單內')
    need(not reviewer or (mode=='team' and reviewer in names and reviewer!=host),'驗收者限分工模式，並須與主持人不同')
    steps=[]
    def add(n,label,task,cut=None):
        p=profiles[n]
        steps.append(dict(who=n,label=label,task=task,cut=len(steps) if cut is None else cut,agent=p))
    if mode=='solo':
        add(host,'單席回答','獨立回答問題，標示不確定性與驗證方式。')
    elif mode=='roundtable':
        for n in names:add(n,'獨立提案','依自己的專業獨立提出方案、假設和驗證方式。',0)
        for n in names:add(n,'交叉評論','引用其他成員的一項提案，提出具體反例與改進。',len(names))
        add(host,'圓桌總結','列出共識、分歧、缺少的證據和最小試驗。')
    elif mode=='debate':
        need(len(names)==4 and host==names[0],'辯論請依序指定四位正方、反方、查核、裁決，不另設主持人')
        for n,(label,task) in zip(names,[('正方','提出可反駁主張與成功條件。'),('反方','找出反例、成本及替代方案。'),('查核','逐項查核證據與假設，禁止假稱已外查。'),('裁決','根據證據裁決，列出翻案條件。')]):add(n,label,task)
    elif mode=='team':
        people=[n for n in names if n!=host]
        reviewer=reviewer or people[-1]
        if len(people)>1:people.remove(reviewer)
        roles={n:profiles[n]['role'] for n in people}
        add(host,'拆解','依職責分派每人一件互補文字任務，僅回傳 JSON 物件，以下各鍵的值改為任務與驗收條件：'+json.dumps(roles,ensure_ascii=False))
        for n in people:add(n,'執行子任務','依分派交付具體設計與驗收。',1)
        add(reviewer,'驗收','指出缺漏、未驗證與自評限制。')
        add(host,'整合交付','整合修正、未決事項與驗證步驟。')
    else:raise ValueError('未知模式')
    if mode=='team' and len(people)==1 and reviewer in people:
        steps[-2]['task']+=' 你兼任執行者，必須揭露自評。'
    return dict(mode=mode,model='',steps=steps,roster=names,host=host,reviewer=reviewer,format=1)

def local_guard(p):
    if runtime.local_only and runtime.mode!='demo':
        need(p['adapter']=='chat' and endpoint(p['endpoint']).hostname=='127.0.0.1',
             'Local-only mode requires a Chat Completions endpoint on 127.0.0.1')

def check_live(cfg,line=False):
    current=read()
    for s in cfg['steps']:
        p=validate(s['agent'])
        local_guard(p)
        need(p['name']==s['who'] and current.get(p['name'])==p and p['enabled'] and (not line or p['line']),'成員設定已變動或停用，請核對原始設定')
        a=p['adapter']
        if runtime.mode=='demo':continue
        if a=='plugin':
            import extension
            extension.path(p['model'])
        elif a in CLI:need(shutil.which(CLI[a]),'缺少 '+CLI[a])
        elif endpoint(p['endpoint']).scheme=='https':need(api_token(p),'缺少 '+keyname(p))

def details(cfg):
    people={s['who']:s['agent'] for s in cfg['steps']}
    return '\n'.join(describe(people[n]) for n in cfg['roster'])

def menu():
    while True:
        people=list(read().values())
        print('\nSynedria ｜ Agent 管理 · 不呼叫模型')
        for idx,p in enumerate(people,1):
            print(f"{idx:>2}  {describe(p)}\n    {p['personality']}")
        print('1 新增分身   2 編輯個性與職責   3 啟用或停用   4 切換 LINE 可見性   5 新增相容 API   Enter 離開')
        op=input('操作 > ').strip()
        if not op:return
        try:
            need(op in ['1','2','3','4','5'],'無效選項')
            new=op in ('1','5')
            if op=='5':
                p=dict(adapter='chat',model=input('模型 ID > ').strip(),endpoint=input('完整網址，以 /chat/completions 結尾，不含金鑰 > ').strip(),role='',personality='')
            else:
                idx=int(input('以哪個成員為範本（編號）> ' if new else '成員編號 > '))
                need(1<=idx<=len(people),'沒有此編號')
                p=people[idx-1].copy()
            if new:p.update(name=ident(input('新名稱（英數或底線，英文開頭）> ').strip()),line=False,enabled=True)
            if op in ('1','2','5'):
                for field,title in [('role','專業職責'),('personality','個性和具體行為')]:
                    p[field]=input(f"{title} [{p[field]}] > ").strip() or p[field]
            elif op=='3':p['enabled']=not p['enabled']
            elif op=='4':p['line']=not p['line']
            validate(p)
            print(describe(p),'\n',p['personality'])
            if p['adapter']=='chat':print('請只使用可信服務。HTTPS 金鑰環境變數',keyname(p),'，請勿將金鑰寫入設定。')
            if input('輸入 y 儲存，Enter 放棄 > ').strip().lower()=='y':save(p,new)
        except ValueError as e:print('未儲存',e)
