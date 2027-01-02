"""Shared roundtable protocol and recoverable dynamic calls. No external dependencies."""
import hashlib,json,random,re,secrets,time
from roster import need
STYLES={'standard':'圓桌','quick':'快議','blind':'盲評'}
def backend(p):
    return p['adapter'],p['model'],p['endpoint']

def prepare(cfg,style='standard'):
    need(style in STYLES,'未知流程')
    need(style=='standard' or cfg['mode']=='roundtable','快議及盲評僅供動態圓桌')
    cfg.update(edition=43,style=style)
    steps=cfg['steps']
    if cfg['mode']=='team':
        steps[0]['task']+=' 每人任務須標明目標、排除範圍、可用資料、產出格式和可重現的驗收條件。不得分配重複範圍。'
        steps[-2]['task']+=' 逐項對照原始要求、負責人、交付證據、缺口和通過條件，沒有證據時標註待驗。'
        return cfg
    if cfg['mode']!='roundtable':return cfg
    n=len(cfg['roster'])
    if style=='quick':
        cfg['steps']=steps[:n]+[steps[-1]]
        steps[-1].update(cut=n,task='僅根據獨立提案摘要建議、主要歧見、尚缺的驗證。標示本次未交叉評論。')
    if style=='blind':
        need(n>=3,'盲評至少需要三位成員')
        need(len({backend(s['agent']) for s in steps[:n]})==n,'盲評要求不同後端設定，請移除同一模型的分身')
        labels=list('ABCDEFGH')[:n]
        random.SystemRandom().shuffle(labels)
        cfg['labels']=dict(zip(cfg['roster'],labels))
        for i in range(n):
            steps[i]['task']+=' 禁止自我介紹或署名，僅交付主張、依據和可反駁條件。'
            order=[cfg['roster'][(i+j)%n] for j in range(1,n)]
            steps[n+i].update(order=order,task='對每份方案依代號列出證據、可行性、最大風險及能推翻它的測試，最後推薦一項並說明理由。資料不足可保留。禁止推測作者。')
        steps[-1]['task']='依代號整理提案與評論，說明哪些主張被推翻、尚缺何種證據、少數意見與下一步。不可將多數意見當成已驗證的事實。'
    return cfg

def discussion(cfg,h,i,prior=()):
    step=cfg['steps'][i]
    if cfg.get('style')!='blind':
        return list(prior[:1])+list(prior[max(1,len(prior)-10):])+[(x[1],x[2]) for x in h[:1+step['cut']]]
    labels=cfg['labels']
    names=cfg['roster']
    def redact(text):
        for name in sorted(names,key=len,reverse=True):
            text=re.sub(r'(?<![A-Za-z0-9_])'+re.escape(name)+r'(?![A-Za-z0-9_])','[成員]',text,flags=re.I)
        return text
    result=[('User',h[0][2])]
    if i<len(names):return result
    proposals={x[1]:redact(x[2]) for x in h[1:1+len(names)]}
    for who in step.get('order',sorted(names,key=labels.get)):
        result.append(('方案'+labels[who],proposals[who]))
    if i==len(cfg['steps'])-1:
        result.extend(('評論'+str(j),redact(x[2])) for j,x in enumerate(h[1+len(names):],1))
    return result

def recipients(cfg):
    return {(s['who'],*backend(s['agent'])) if 'agent' in s else (s['who'],s['who'],cfg.get('model','') if s['who']=='Gemini' else '','') for s in cfg['steps']}

def follow_check(old,new,share):
    need(new.get('style')!='blind','盲評請使用 start 開新會議，避免帶入以前的署名內容')
    added=recipients(new)-recipients(old)
    if added:
        need(share,'參與成員或後端改變。預設不傳舊發言。請用 start，或核對後在 follow 加 --share-history 明確同意分享。')
        print('歷史也將傳給',sorted(a[0] for a in added))

def checkpoint(db,cfg,seq):
    with db:
        need(db.execute('update runs set spec=? where first_seq=?',(json.dumps(cfg,ensure_ascii=False),seq)).rowcount==1,'缺少本輪設定')

import reliability

def call(db,cfg,h,i,info,invoke,retry=False,delegate=None):
    if cfg.get('edition')!=43:return invoke()
    seq=h[0][0]
    entry=cfg.setdefault('trace',{}).get(str(i))
    data=json.dumps([cfg['steps'][i],info],ensure_ascii=False,sort_keys=True).encode()
    sig=hashlib.sha256(data).hexdigest()
    if entry:
        need(entry['input']==sig,'本輪輸入或記憶已變更，請保留原紀錄並重新開會')
        if entry['state']=='saved':
            print('沿用已保存的回覆，不重送模型')
            return entry['body']
        need(retry,'上次模型呼叫結果不明，可能已計費，未重送。確認風險後才使用 resume --retry-unknown')
    row=dict(who=cfg['steps'][i]['who'],state='calling',input=sig,attempts=(entry or {}).get('attempts',0)+1)
    row['previous']=reliability.prior(entry)
    if delegate:row['delegate']=delegate
    import observatory
    row.update(context=observatory.capture(info,cfg),started=int(time.time()))
    observatory.usage.set(None)
    observatory.charge.set(None)
    cfg['trace'][str(i)]=row
    checkpoint(db,cfg,seq)
    t=time.monotonic()
    try:body=invoke()
    except Exception as exc:
        reliability.failed(row,exc,int((time.monotonic()-t)*1000))
        checkpoint(db,cfg,seq)
        raise
    if observatory.charge.get() is not None:row['cost_usd']=observatory.charge.get()
    if observatory.usage.get():row['usage']=observatory.usage.get()
    row.update(state='saved',body=body,chars=len(body),elapsed_ms=int((time.monotonic()-t)*1000))
    checkpoint(db,cfg,seq)
    return body

def recorded(db,cfg,h,i):
    if cfg.get('edition')==43:
        row=cfg['trace'][str(i)]
        row.pop('body',None)
        row['state']='recorded'
        checkpoint(db,cfg,h[0][0])

def describe(cfg):
    return STYLES.get(cfg.get('style','standard'),'圓桌') if cfg['mode']=='roundtable' else cfg['mode']

def audit(cfg,h):
    print('最新一輪',describe(cfg),'原題序號',h[0][0],'· 已保存發言',len(h)-1,'/',len(cfg['steps']))
    for name,label in cfg.get('labels',{}).items():print('方案'+label,name)
    for i,s in enumerate(cfg['steps']):
        r=cfg.get('trace',{}).get(str(i),{})
        state=('已發布' if h[i+1][3] else '已存待發') if i+1<len(h) else r.get('state','無紀錄')
        print(i+1,s['who'],s['label'],state,'嘗試',r.get('attempts','-'),'耗時ms',r.get('elapsed_ms','-'),'回覆字元',r.get('chars','-'))
