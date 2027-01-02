"""Only project-approved, relevant facts may cross participating providers."""
import re, json, hashlib
PROFILE='''Synedria Community Edition v1.0.0-beta.7。提供需人工核准且逐場選用的流程策略、規則反思、受控議會重演、獨立席位平行議會、Agent 大盤、人工介入中心、監控中心、分權送審、單席回答、案件複審提醒、唯讀 MCP、選用 Muse 與 macOS 登入常駐設定。已實作即時逐席檢視、會議暫停、決策簿、動態組隊、角色、文字 API、快議、圓桌、盲評、辯論、分工、離線結構檢查、SQLite Schema 5 與選用的 Schema 6 案件簿、身分與任務佇列、Studio、備份與空白目標還原。核准交易內撤銷舊版、更新候選及記錄事件，active_fact 限制每組 project/scope/fact_key 最多一筆 approved，revision 阻擋舊版本。程式有此設計不等於正式資料庫已驗證。Studio 可人工判讀主張與引文、回填核准決策結果、並列提案與互評。支援公開 GitHub 文件及程式碼分段選取，Studio 可選用唯讀公開搜尋，僅依傳入的摘錄引用。未提供自主工具執行、外部事實查核、向量資料庫或雙機同步。只列出實際傳入的記憶，不把系統說明當作核准記憶。'''
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
BUDGETS={'standard':(5,1200),'expanded':(12,7200),'none':(0,0)}

def language(topic, requested='auto'):
    if requested not in ('auto','en','zh-TW'):
        raise ValueError('Invalid response language')
    if requested!='auto':
        return requested
    return 'zh-TW' if re.search('[一-鿿]',topic) else 'en'

def select(db,project,topic,budget='standard'):
    if budget not in BUDGETS:
        raise ValueError('Invalid memory budget')
    count,characters=BUDGETS[budget]
    import insights
    if not count:
        return []
    state=insights.safety(db) if db.execute('pragma user_version').fetchone()[0]>=4 else dict(ok=True,notice=None)
    if state['notice'] or not state['ok']:
        return []
    q=topic.casefold()
    q=re.sub(r'[^。！？?\n]*?(?:收到|載入|注入|提供|取得|引用|列出|有哪些|有哪幾)[^。！？?\n]{0,15}記憶[？?。！]*(?=\s|$)',lambda m: m[0] if re.search('交易|原子|撤銷|備份|記憶管理|m[0-9]+',m[0]) else ' ',q)
    terms=set(re.findall(r'(?=([一-鿿]{2}))',q))
    terms.update(re.findall(r'[a-z0-9_]{3,}',q))
    terms-=set('是否 如何 什麼 目前 我們 使用 問題 需要 進行 可以 分析 討論 建議 設計 適合 系統'.split())
    rows=[]
    for i,key,body,origin,ref in db.execute("""select id,fact_key,content,origin,source_ref from memories
        where project=? and scope='project' and status='approved' and (valid_until is null or valid_until>date('now')) order by id desc""",(project,)):
        words=(key+' '+body).casefold()
        exact=bool(re.search(r'(?<![a-z0-9])m'+str(i)+r'(?![a-z0-9])',q)) or key.casefold() in q
        score=100*exact+sum(t in words for t in terms)
        if key=='memory.version.atomic_update':
            if not exact and not re.search('記憶.{0,10}(核准|版本|撤銷|交易|更新|原子)|核准.{0,8}記憶|交易原子性|原子更新|aba 問題|expected_revision',q):continue
            score+=8
        if score:rows.append((score,i,dict(id=i,key=key,scope='project',content=body,origin=origin,source=ref)))
    result=[]
    for _,_,m in sorted(rows,reverse=True):
        if len(result)>=count:break
        if sum(len(x['content']) for x in result)+len(m['content'])<=characters:result.append(m)
    return result
def attach(cfg,project,memo):
    cfg['context46']=True
    cfg['shared_ids']=['M'+str(m['id']) for m in memo]
    cfg['memory_hash']=digest(memo)
    cfg['project46']=project
    cfg['profile']=PROFILE
    if cfg['mode']=='roundtable':
        cfg['steps'][-1]['task']+=' 首行以「結論」給出建議，接著各一行「分歧」「下一步」，三行合計限 230 字。之後才列詳細依據。'
def enrich(info,cfg):
    if not cfg.get('context46'):return
    team=dict(project=cfg['project46'],process=cfg['style'] if cfg['mode']=='roundtable' else cfg['mode'],count=len(cfg['roster']))
    if cfg['style']!='blind':
        team['host']=cfg['host']
        team['participants']=[dict(name=n,role=next(s['agent']['role'] for s in cfg['steps'] if s['who']==n),
            tasks=[s['label'] for s in cfg['steps'] if s['who']==n]) for n in cfg['roster']]
    info['team']=team
    info['output_language']=cfg.get('output_language',language(info.get('topic','')))
    info['system']={
        'version':cfg.get('runtime',{}).get('version','1.0.0-beta.7'),'channel':cfg.get('source','LINE' if cfg.get('line46') else 'CLI'),
        'checked_before_run':(['離線模擬'] if cfg.get('runtime',{}).get('mode')=='demo' else (['Room 可讀'] if cfg.get('runtime',{}).get('openab',True) else [])+['成員設定檢查']),
        'not_verified':['各家後續呼叫可用性','模型專業優劣','外部資料正確性'],
        'planned_calls':len(cfg['steps']),'history':'本次參與者以 team 為準，未列入的成員不可假設已在場。'
    }
