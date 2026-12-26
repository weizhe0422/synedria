"""Blind human evaluation kit from completed owner-chosen meetings. No model calls."""
import csv,re,random,json,time
import engine as e,kairos046 as k
from gateway040 import need
def build(ids):
    need(2<=len(set(ids))==len(ids)<=6,'請給 2–6 個不同的會議 ID')
    packets=[]
    with e.db() as c:
        for sid in ids:
            need(re.fullmatch(r'[a-f0-9]{16}',sid) and c.execute("select 1 from meetings where sid=? and project=?",(sid,e.P)).fetchone(),'找不到會議')
            cur=k.current(c,sid)
            need(cur and not k.unfinished(cur),'僅接受已完成的會議')
            cfg,h=cur
            names=cfg.get('roster',[])
            text=h[-1][2]
            for n in sorted(names,key=len,reverse=True):text=re.sub(r'(?<![a-z])'+re.escape(n)+r'(?![a-z])','[成員]',text,flags=re.I)
            packets.append(dict(id=sid,topic=h[0][2],text=text,participants=names,mode=cfg.get('mode'),memory_ids=cfg.get('shared_ids',[]),budget=cfg.get('memory_budget'),source_digests=[x['sha256'] for x in cfg.get('research',[])],ms=sum(r.get('elapsed_ms',0) for r in cfg.get('trace',{}).values()),steps=len(h)-1))
    need(len({p['topic'] for p in packets})==1,'請使用完全相同的原題')
    random.SystemRandom().shuffle(packets)
    out=k.ROOT/'artifacts'/('compare-'+str(time.time_ns()))
    out.mkdir(parents=True,mode=0o700)
    with (out/'score.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['代號','獨有且正確發現數','事實錯誤數','漏項','過期引用數','引用總數','實際費用','閱讀秒數','採用','證據'])
        for i,p in enumerate(packets):
            code=chr(65+i)
            (out/(code+'.txt')).write_text(p['topic']+'\n\n'+p.pop('text'))
            p['code']=code
            writer.writerow([code]+['']*9)
    (out/'key.json').write_text(e.dump(packets))
    return out
