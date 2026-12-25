"""Bounded, deterministic selection and independent transcript checks."""
import re,json
import roster,council
from gateway040 import need

TYPES={'單席':('solo','standard'),'快議':('roundtable','quick'),'盲評':('roundtable','blind'),'圓桌':('roundtable','standard'),'辯論':('debate','standard'),'分工':('team','standard')}
GROUPS=[
 ('資料庫|交易|sqlite|程式|測試|sql|工程|驗收|debug','測試|工程|驗收|資料庫'),
 ('架構|設計|規格|整合|搬遷|系統','架構|整合|主持'),
 ('繁中|長文|文件|比對|中文|摘要','長文|比對|中文|知識'),
 ('研究|旅遊|比較|使用者|產品|ux|介面','研究|體驗|比較'),
 ('故障|根因|風險|反例|失敗|挑戰|事故','挑戰|反例|根因|故障|風險')]
def suggest(topic,limit=5):
    need(3<=limit<=12,'預算限 3 至 12 次')
    rows=[]
    for p in roster.read().values():
        if not(p['enabled'] and p['line']):continue
        why=[]
        for query,skill in GROUPS:
            hit=re.search(query,topic,re.I)
            if hit and re.search(skill,p['role']+' '+p['personality']):why.append(hit[0])
        rows.append((len(why),p,why))
    rows.sort(key=lambda r:(-r[0],r[1]['name']))
    result=[];seen=set()
    for _,p,w in rows:
        key=council.backend(p)
        if key in seen:continue
        seen.add(key)
        result.append(dict(name=p['name'],why='、'.join(w) or '補足不同後端'))
        if len(result)>=min(4,limit-1):break
    need(len(result)>=2,'請啟用至少兩個不同模型後端')
    return result

def check(cfg,h):
    steps=cfg['steps']
    got=h[1:]
    named=[s['who'] for s in steps]
    checks={'發言數符合計畫':len(got)==len(steps),'依序發言':named==[r[1] for r in got],
        'Room 發布標記':all(r[3] for r in h),'發言皆有內容':all(r[2].strip() for r in got),
        '執行紀錄完整':all(cfg.get('trace',{}).get(str(i),{}).get('state')=='recorded' for i in range(len(steps)))}
    if cfg.get('style')=='blind':
        n=len(cfg['roster'])
        checks['盲評排除自評']=all(len(s.get('order',[]))==n-1 and set(s['order'])==set(cfg['roster'])-{s['who']} for s in steps[n:n*2])
    if 'shared_ids' in cfg:
        found=set(re.findall(r'(?<![a-zA-Z0-9])M[0-9]+(?![a-zA-Z0-9])',' '.join(r[2] for r in got)))
        checks['未提及未注入記憶編號']=not(found-set(cfg['shared_ids']))
    if cfg['mode']=='team':
        checks['交付章節齊全']=bool(got) and all('## '+x in got[-1][2] for x in ['目標與範圍','完整交付','驗收與證據','風險與缺口','下一步','決策草案'])
    return checks

def readable(text):
    result=[];fence=False
    for line in text.splitlines():
        if line.lstrip().startswith('```'):
            fence=not fence
            continue
        if not fence:
            line=re.sub(r'^\s*(?:#{1,6}|>)\s*','',line).replace('**','').replace('`','')
            if re.fullmatch(r'[| :\-]{3,}',line):continue
            if line.startswith('|') and line.endswith('|'):line=' · '.join(col.strip() for col in line.strip('|').split('|'))
        result.append(line)
    return '\n'.join(result)
