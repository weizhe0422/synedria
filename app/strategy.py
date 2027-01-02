"""Local reflection and opt-in procedural memory. Never treat model text as instructions."""
import json
import time
import secrets
import council
import insights
import observatory
import kairos046 as k
import knowledge
import research
import runtime
import session
from gateway040 import need, transaction

RULES = {
    'evidence': '逐項列出主張、來源及反證。區分逐字相符與內容足以支持，缺少來源時標示證據不足。',
    'coverage': '逐席核對實際參與、代評與缺席。保留少數意見，缺席不可算作同意。',
    'test': '列出能推翻主要假設的最小測試、預期觀測與停止條件。明確區分建議和實測結果。',
    'uncertainty': '先列出未知條件，再提出兩個可區分的解釋。沒有足夠證據時保留無法判定。',
}


def events(c, project, owner):
    sql = """select id,result from jobs where project=? and identity_id=?
        and mode='line46' and state='done' and instr(result,'"strategy_events"')>0 order by rowid desc"""
    for sid, raw in c.execute(sql, (project, owner)):
        for item in json.loads(raw).get('strategy_events', []):
            yield sid, item


def library(c, project, owner):
    rows = {}
    for sid, event in events(c, project, owner):
        row = rows.setdefault(event['key'], dict(source=sid, history=[]))
        row.update(event)
        row['history'].append(dict(state=event['state'], at=event['at']))
    if rows:
        sql="""select result from jobs where project=? and identity_id=? and mode='line46'
               and state='done' and instr(result,'"replay_grade"')>0"""
        for raw, in c.execute(sql,(project,owner)):
            score=json.loads(raw).get('replay_grade')
            if score and score['key'] in rows:
                counts=rows[score['key']].setdefault('ratings',dict(n=0,better=0,tie=0,worse=0,inconclusive=0,mixed=0))
                counts[score['rating']]+=1
                counts['n']+=1
                counts['mixed']+=int(bool(score['other_changes']))
    return sorted(rows.values(), key=lambda r: -r['at'])


def snapshot(c, project, owner, key):
    health = insights.safety(c)
    need(health['ok'] and not health['notice'], '請先核對記憶完整性與還原時間')
    row = next((r for r in library(c, project, owner) if r['key']==key), None)
    need(row and row['state']=='approved' and RULES.get(row['rule'])==row['text'], '策略未核准、已變更或已撤銷')
    return {field:row[field] for field in ('key','rule','text','source','at')}


def validate(c, project, owner, cfg):
    selected = cfg.get('strategy')
    if selected:
        need(selected == snapshot(c, project, owner, selected['key']), '策略已變更')
    if cfg.get('replay_of') and cfg.get('research'):
        need(research.enabled(), '研究功能已停用')


def eligible(cfg):
    return (cfg.get('mode')=='roundtable' and cfg.get('source')=='Studio'
            and not any(cfg.get(key) for key in ('parent_sid','incident','replay_of','skills'))
            and cfg.get('runtime',{}).get('mode')==runtime.mode)


def reflection(c, project, owner, sid):
    report = insights.packet(c, project, owner, sid)
    cfg, _ = k.current(c, sid)
    turns = report['turns']
    trace = cfg.get('trace', {})
    findings = []

    def suggest(rule, reason, steps):
        findings.append(dict(rule=rule, text=RULES[rule], reason=reason, steps=steps))

    gaps = [t['step'] for t in turns if t['skipped'] or t['delegate']]
    retry = [t['step'] for t in turns if trace.get(str(t['step']-1),{}).get('attempts',1)>1]
    mismatch = [t['step'] for t in turns if any(not q['matched'] for q in t['citations'])]
    review = [t['step'] for t in turns if t['label']=='交叉評論' and not t['skipped']]
    if gaps or retry:
        suggest('coverage', f'略過或代評 {len(gaps)} 步，重試 {len(retry)} 步', sorted(set(gaps+retry)))
    if report['sources']:
        suggest('evidence', f'引文待查 {len(mismatch)} 步，逐字相符仍需核對語意', mismatch or review or [len(turns)])
    else:
        suggest('uncertainty', '本場未附研究摘錄', [len(turns)])
    if not any(x.get('kind')=='outcome' for x in report['entries']):
        suggest('test', '決策報告尚未回填結果', [len(turns)])
    _,data,_,_=session.load(c,project,owner,sid)
    conditions=dict(models=[s['agent'] for s in cfg['steps']],mode=cfg.get('style'),
                    language=cfg.get('output_language'),version=cfg.get('runtime',{}).get('version'),
                    memory=[cfg.get('memory_hash'),cfg.get('memory_budget')],
                    sources=cfg.get('research',[]),parallel=cfg.get('parallel',1),
                    notes=[(x['start'],x['text']) for x in data.get('live',{}).get('notes',[])],
                    interventions=[(t['step'],t.get('delegate'),t.get('skipped')) for t in turns if t.get('delegate') or t.get('skipped')],
                    strategy=cfg.get('strategy'))
    return dict(conditions={key:knowledge.digest(value) for key,value in conditions.items()},
                metering=observatory.metering(trace),grade=data.get('replay_grade'),
                findings=findings, review=len(review), gaps=len(gaps), mismatch=len(mismatch),
                sources=len(report['sources']), answer=turns[-1]['text'], topic=report['topic'],
                version=cfg.get('runtime',{}).get('version'), strategy=cfg.get('strategy'),
                replay=cfg.get('replay_of'), eligible=eligible(cfg), roster=cfg['roster'],
                memory=len(cfg.get('shared_ids',[])), parallel=cfg.get('parallel',1),
                ms=sum(t.get('elapsed_ms') or 0 for t in trace.values()))


def view(c, project, owner, sid):
    result = reflection(c, project, owner, sid)
    if result['replay']:
        result['original'] = reflection(c, project, owner, result['replay'])
        result['changes']=[name for name,v in result['conditions'].items() if v!=result['original']['conditions'][name]]
        del result['original']['conditions']
    del result['conditions']
    return result


def grade(c,project,owner,x):
    with transaction(c):
        sid=x['id']
        state,data,_,_=session.load(c,project,owner,sid)
        need(state=='done' and 'replay_grade' not in data,'請重新整理，僅限已完成且未評分的重演')
        result=view(c,project,owner,sid)
        need(result['replay'] and result['strategy'] and 'strategy' in result['changes'],'請比較使用不同策略的重演')
        rating=x.get('rating')
        note=k.clean(str(x.get('note') or '')).strip()
        need(rating in ('better','tie','worse','inconclusive') and 0<len(note)<=400
             and not observatory.secret.search(note),'請填寫評分與 1–400 字不含密鑰的依據')
        data['replay_grade']=dict(key=result['strategy']['key'],rating=rating,note=note,actor=owner,
                                 at=int(time.time()),other_changes=[a for a in result['changes'] if a!='strategy'])
        c.execute("update jobs set result=? where id=?",(json.dumps(data,ensure_ascii=False),sid))
        return data['replay_grade']


def record(c, project, owner, x):
    with transaction(c):
        sid = x['id']
        state, data, _, _ = session.load(c, project, owner, sid)
        need(state=='done', '僅接受已完成會議')
        history = data.setdefault('strategy_events', [])
        action = x['action']
        if action=='candidate':
            finding = next((f for f in reflection(c,project,owner,sid)['findings'] if f['rule']==x['rule']), None)
            need(finding and not any(e.get('rule')==x['rule'] for e in history), '建議不存在或已送審')
            item = dict(finding, key=secrets.token_hex(10))
        else:
            row = next((r for r in library(c,project,owner) if r['key']==x['key'] and r['source']==sid), None)
            need(row and action in {'candidate':('approved','rejected'),'approved':('revoked',)}.get(row['state'],()), '策略狀態已變更')
            item = dict(key=row['key'])
        history.append(dict(item, state=action, at=time.time(), actor=owner))
        c.execute("update jobs set result=? where id=?", (json.dumps(data,ensure_ascii=False),sid))
        return item['key']


def prepare(c, project, owner, sid, agent):
    state, _, _, topic = session.load(c,project,owner,sid)
    need(state=='done', '會議尚未完成')
    cfg, h = k.current(c,sid)
    need(eligible(cfg) and topic==h[0][2], '僅限同模式 Studio 原始圓桌、盲評或快議，不含技能及案件')
    if agent:
        need(agent in cfg['roster'], '請選擇原席位')
        result = reflection(c, project, owner, sid)
        topic = '只檢討會議流程。根據下列統計提出一個可驗證的改進方法、反例與衡量方式，不推測議題或答案。\n' + '\n'.join(
            f"步驟 {f['steps']}：{f['reason']}" for f in result['findings'])
        return '單席 @'+agent+' '+topic, cfg
    return council.STYLES[cfg['style']]+' @'+','.join(cfg['roster'])+' '+topic, cfg
