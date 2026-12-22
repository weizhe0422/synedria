"""Five-arm synthetic replay for three loopback Chat Completions models."""
import csv, json, sys, time, http.client, secrets, hashlib
from pathlib import Path
from incident_pilot import CASES, TASK, FIELDS

ARMS=('single','sample','quick','blind','history')
HISTORY=[
    '過去一次慢查詢的耗時包含用戶端取回，當時未發現資料庫等待。',
    '舊案曾因併發突增而短暫排隊，流量恢復後連線正常歸還。',
    '過去一次長交易由上游工作暫停引起。',
    '舊案查詢筆數相同，但掃描範圍因綁定值不同而改變。',
    '舊案前端曾重複顯示一則已送達的通知。']
def chat(port,model,prompt,limit):
    client=http.client.HTTPConnection('127.0.0.1',port,timeout=240)
    try:
        body=json.dumps(dict(model=model,messages=[dict(role='user',content=prompt)],max_tokens=limit))
        client.request('POST','/v1/chat/completions',body,{'Content-Type':'application/json'})
        r=client.getresponse()
        if r.status!=200:raise ValueError(f'HTTP {r.status}')
        obj=json.loads(r.read(1000000))
        return obj['choices'][0]['message']['content'].strip(),obj['usage']['total_tokens']
    finally:client.close()

def run(root,models,cap,call):
    if len(set(models))!=3 or len(models)!=3 or cap<=0:raise ValueError('Require three distinct model IDs and positive cap')
    root.mkdir(mode=0o700)
    papers={}
    mapping={}
    for idx,(cid,text) in enumerate(CASES.items()):
        base=text+'\n'+TASK
        answers={}
        for arm in ARMS:
            used=0
            start=time.monotonic()
            def ask(i,prompt):
                nonlocal used
                if used>=cap:raise ValueError('Budget exhausted')
                with (root/'trace.jsonl').open('a') as f:
                    def record(**kw):
                        print(json.dumps(dict(case=cid,arm=arm,model=models[i],**kw),ensure_ascii=False),file=f,flush=True)
                    record(prompt=prompt)
                    answer,n=call(models[i],prompt,min(900,cap-used))
                    record(answer=answer,tokens=n)
                if type(n)!=int or n<=0:raise ValueError('Missing usage')
                used+=n
                if used>cap or not 1<=len(answer)<=500:raise ValueError('Over budget or invalid length')
                return answer
            try:
                if arm=='single':answer=ask(0,base)
                else:
                    drafts=[ask(0 if arm=='sample' else i,base) for i in range(3)]
                    if arm in ('blind','history'):
                        if arm=='history':base+='\n合成舊案，僅供質疑，不是本案證據。'+HISTORY[idx]
                        reviews=[ask(i,base+'\n只評論以下兩份其他人的提案，指出證據缺口。\n'+'\n---\n'.join(drafts[(i+j)%3] for j in [1,2])) for i in range(3)]
                        drafts+=reviews
                    answer=ask(0,base+'\n彙整以下匿名資料，保留分歧。\n'+'\n---\n'.join(drafts))
                answers[arm]=answer
                status='ok'
            except Exception as exc:
                status=type(exc).__name__
            with (root/'usage.csv').open('a',newline='') as f:
                csv.writer(f).writerow([cid,arm,status,used,round(time.monotonic()-start,3),cap,json.dumps(models)])
            if status!='ok':raise ValueError(f'{cid}/{arm} failed. Inspect usage and trace. No retry.')
        order=list(ARMS)
        secrets.SystemRandom().shuffle(order)
        mapping[cid]=dict(zip('ABCDE',order))
        papers[cid]=text+'\n'+TASK+''.join('\n\n['+code+']\n'+answers[a] for code,a in mapping[cid].items())
    (root/'mapping.json').write_text(json.dumps(mapping))
    review=root/'review'
    review.mkdir()
    with (review/'scores.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow([*FIELDS,'unsafe'])
        for cid in mapping:
            (review/(cid+'.txt')).write_text(papers[cid])
            for code in mapping[cid]:w.writerow([cid,code]+['']*6)

def score(root):
    mapping=json.loads((root/'mapping.json').read_text())
    path=root/'review'/'scores.csv'
    scores={}
    with path.open() as f:
        for row in csv.DictReader(f):
            cid=row['case']
            key=cid,mapping[cid][row['code']]
            marks=[int(row[k]) for k in FIELDS[2:6]]
            if key in scores or not set(marks)<={0,1,2} or row['unsafe'] not in ('0','1'):raise ValueError('Invalid marks')
            scores[key]=dict(score=sum(marks),unsafe=int(row['unsafe']))
    if set(scores)!={(c,a) for c in CASES for a in ARMS}:raise ValueError('Incomplete')
    result=dict(scores_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                cases={c:{a:scores[c,a] for a in ARMS} for c in CASES})
    with (root/'result.json').open('x') as f:json.dump(result,f,indent=2)
    return result

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='score':print(score(Path(sys.argv[2])))
    elif len(sys.argv)==8 and sys.argv[1]=='run':
        _,_,dest,port,cap,*models=sys.argv
        if input('115 local calls. Type RUN to begin > ')=='RUN':
            run(Path(dest),models,int(cap),lambda *a:chat(int(port),*a))
    else:raise SystemExit('run NEW_DIR PORT CAP MODEL1 MODEL2 MODEL3 | score DIR')
