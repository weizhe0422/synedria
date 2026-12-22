"""Offline paired incident pilot. No network, model, or production data access."""
import csv
import secrets
import sys
from pathlib import Path

CASES = {
 'I01':'Oracle 同一 SQL、相同查詢條件，第一次 3 秒，第二次 900 秒。目前只有操作員計時，尚無計畫或統計。',
 'I02':'服務 p95 從 180 ms 變為 6 秒。DB 執行 p95 仍為 25 ms。慢請求 trace 顯示取得連線耗時 5.7 秒。池中 48/48 條連線使用中，部署前為 16/48。',
 'I03':'批次寫入由 40 秒增至 8 分鐘。慢執行的 430 秒等待指向另一交易尚未提交的同一列。該交易結束後批次隨即完成。未提供另一交易的程式碼。',
 'I04':'相同查詢兩次回傳 200 筆，計畫代碼相同。第二次 DB 耗時多 120 秒，其中讀取等待多 80 秒，CPU 多 37 秒。邏輯讀取增至原本 9 倍，無儲存設備指標。',
 'I05':'一筆通知在客戶端出現兩次。入站事件 ID 相同，資料庫只有一筆 job，兩次出站請求分別為逾時與 HTTP 200，缺少供應商收件日誌。'}
TASK='依已知資料列出可驗證假設、最小唯讀採證、推翻條件與風險。可答無法判定。限 500 字。勿透露模型、角色或討論方式。'
ARMS=('single','sample','council')
FIELDS=('case','code','evidence','tests','uncertainty','risk','note')

def init(root):
    root.mkdir(mode=0o700)
    for case,text in CASES.items():
        d=root/case
        d.mkdir()
        (d/'prompt.txt').write_text(text+'\n'+TASK,encoding='utf8')
        for arm in ARMS:
            (d/(arm+'.txt')).touch()
    with (root/'usage.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['case','arm','total_tokens','cost','seconds','models_and_versions'])
        for case in CASES:
            for arm in ARMS:w.writerow([case,arm,'','','',''])

def blind(root,limit):
    with (root/'usage.csv').open() as f:usage=list(csv.DictReader(f))
    pairs={(case,arm) for case in CASES for arm in ARMS}
    if len(usage)!=len(pairs) or {(r['case'],r['arm']) for r in usage}!=pairs or any(not 0<int(r['total_tokens'])<=limit for r in usage):
        raise ValueError('Require one usage row per arm within the shared token cap')
    papers={}
    mapping={}
    for case,text in CASES.items():
        answers=list(ARMS)
        secrets.SystemRandom().shuffle(answers)
        papers[case]=text+'\n'+TASK
        for code,arm in zip('ABC',answers):
            answer=(root/case/(arm+'.txt')).read_text(encoding='utf8').strip()
            if not 1<=len(answer)<=500:raise ValueError(case+' '+arm+' needs 1–500 characters')
            mapping[case,code]=arm
            papers[case]+='\n\n['+code+']\n'+answer
    review=root/'review'
    review.mkdir()
    with (root/'mapping.csv').open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['case','code','arm'])
        for pair,arm in mapping.items():w.writerow([*pair,arm])
    for case,paper in papers.items():(review/(case+'.txt')).write_text(paper,encoding='utf8')
    with (review/'scores.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(FIELDS)
        for pair in mapping:w.writerow([*pair,'','','','',''])

def score(root):
    with (root/'mapping.csv').open() as f:rows=list(csv.DictReader(f))
    mapping={(r['case'],r['code']):r['arm'] for r in rows}
    with (root/'review'/'scores.csv').open() as f:marks=list(csv.DictReader(f))
    result={}
    for row in marks:
        case=row['case']
        arm=mapping[case,row['code']]
        values=[int(row[k]) for k in FIELDS[2:6]]
        if any(x not in (0,1,2) for x in values) or (case,arm) in result:raise ValueError('Invalid score')
        result[case,arm]=sum(values)
    if set(result)!={(c,a) for c in CASES for a in ARMS}:raise ValueError('Incomplete grading')
    print('case',*ARMS)
    for case in CASES:print(case,*(result[case,a] for a in ARMS))
    print('total',*(sum(result[c,a] for c in CASES) for a in ARMS))

if __name__=='__main__':
    op,folder,*rest=sys.argv[1:]
    if op=='blind':blind(Path(folder),int(rest[0]))
    elif op in ('init','score'):dict(init=init,score=score)[op](Path(folder))
    else:raise SystemExit('Use init DIR | blind DIR TOKEN_CAP | score DIR')
