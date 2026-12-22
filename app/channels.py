"""Opt-in private chat bridges. One verified owner, shared AI-Lab, notifications to LINE."""
import os,hmac,hashlib,json,time,secrets,re,getpass,http.client,urllib.parse
from pathlib import Path
import engine as e
from gateway040 import need
DIRECTORY=__import__('runtime').private
FIELDS={'telegram':['owner','bot_token','webhook_secret'],'slack':['owner','team','signing_secret','bot_token'],
    'messenger':['owner','page','app_secret','verify_token','page_token','graph_version'],'discord':['owner','application_id','public_key']}
def path(ch):
    need(ch in FIELDS,'請選 telegram、slack、discord 或 messenger')
    return DIRECTORY/(ch+'.json')
def configure(ch,remove=False):
    import manager
    file=path(ch)
    if remove:
        if input('輸入 REMOVE 解除綁定 > ')=='REMOVE':file.unlink(missing_ok=True)
        return
    print('限已驗證的本人私聊。會共用目前專案 報告與同一份草稿，完成通知傳到 LINE。請填平台 ID，不填顯示名稱。')
    cfg={key:getpass.getpass(key+' > ').strip() for key in FIELDS[ch]}
    need(all(cfg.values()),'欄位不能空白')
    if ch=='telegram':
        need(re.fullmatch('[0-9]+:[A-Za-z0-9_-]+',cfg['bot_token']) and re.fullmatch('[a-zA-Z0-9_-]{24,256}',cfg['webhook_secret']),'Telegram 密鑰格式有誤')
    if ch=='messenger':need(re.fullmatch(r'v\d+\.\d+',cfg['graph_version']) and cfg['page'].isdigit(),'版本或 Page ID 不符')
    if ch=='discord':
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg['public_key']))
    need(input('允許這個帳戶存取歷史報告及確認付費會議，輸入 LINK > ')=='LINK','取消')
    cfg['binding']=secrets.token_hex(12)
    manager.save(file,e.dump(cfg).encode())
    print('已綁定 /im/'+ch)
def read(ch):
    p=path(ch)
    need(p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and not p.stat().st_mode&0o077,'未綁定')
    return json.loads(p.read_text())
def parse(ch,cfg,h,body):
    def eq(a,b):return hmac.compare_digest(str(a).encode(),str(b).encode())
    def fresh(ts):need(abs(time.time()-int(ts))<=300,'expired')
    if ch=='telegram':need(eq(h.get('X-Telegram-Bot-Api-Secret-Token',''),cfg['webhook_secret']),'signature')
    if ch=='slack':
        ts=h.get('X-Slack-Request-Timestamp','0');fresh(ts)
        need(eq(h.get('X-Slack-Signature',''),'v0='+hmac.new(cfg['signing_secret'].encode(),b'v0:'+ts.encode()+b':'+body,hashlib.sha256).hexdigest()),'signature')
    if ch=='messenger':need(eq(h.get('X-Hub-Signature-256',''),'sha256='+hmac.new(cfg['app_secret'].encode(),body,hashlib.sha256).hexdigest()),'signature')
    if ch=='discord':
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        ts=h.get('X-Signature-Timestamp','0');fresh(ts)
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg['public_key'])).verify(bytes.fromhex(h['X-Signature-Ed25519']),ts.encode()+body)
    x=json.loads(body)
    owner=cfg['owner']
    events=[]
    if ch=='telegram':
        m=x.get('message',{});chat=m.get('chat',{})
        if chat.get('type')=='private' and str(chat.get('id'))==owner==str(m.get('from',{}).get('id')) and 'text' in m:events.append((str(x['update_id']),m['text'],owner))
    if ch=='slack':
        if x.get('type')=='url_verification':return [],dict(challenge=x['challenge'])
        m=x.get('event',{})
        if x.get('team_id')==cfg['team'] and m.get('type')=='message' and m.get('channel_type')=='im' and m.get('user')==owner and not m.get('subtype') and 'bot_id' not in m:events.append((x['event_id'],m['text'],m['channel']))
    if ch=='messenger' and x.get('object')=='page':
        for en in x['entry']:
            if en['id']!=cfg['page']:continue
            for m in en.get('messaging',[]):
                msg=m.get('message',{})
                if m['sender']['id']==owner and m['recipient']['id']==cfg['page'] and 'text' in msg and not msg.get('is_echo'):events.append((msg['mid'],msg['text'],owner))
    if ch=='discord':
        if x['type']==1:return [],{'type':1}
        need(x['type']==2 and x.get('application_id')==cfg['application_id'] and x.get('context')==1 and not x.get('guild_id') and x.get('user',{}).get('id')==owner and x['data']['name']=='kairos','限本人 DM')
        events.append((x['id'],x['data']['options'][0]['value'],owner))
    return events,{'ok':True}
def transmit(ch,cfg,target,text):
    if ch=='telegram':host,url,data='api.telegram.org','/bot'+cfg['bot_token']+'/sendMessage',dict(chat_id=target,text=text)
    if ch=='slack':host,url,data='slack.com','/api/chat.postMessage',dict(channel=target,text=text,mrkdwn=False,unfurl_links=False,unfurl_media=False)
    if ch=='messenger':host,url,data='graph.facebook.com','/'+cfg['graph_version']+'/'+cfg['page']+'/messages',dict(recipient={'id':target},message={'text':text},messaging_type='RESPONSE')
    headers={'Content-Type':'application/json'}
    if ch!='telegram':headers['Authorization']='Bearer '+cfg.get('bot_token',cfg.get('page_token',''))
    conn=http.client.HTTPSConnection(host,timeout=8)
    try:
        conn.request('POST',url,e.dump(data).encode(),headers)
        r=conn.getresponse()
        need(r.status==200 and json.loads(r.read()).get('ok',True),'IM reply')
    finally:conn.close()
def reply(record):
    ch,binding,target,text=record
    cfg=read(ch)
    if binding!=cfg['binding']:return
    for i in range(0,len(text),950):transmit(ch,cfg,target,text[i:i+950])
def receive(handler,uid,live,q):
    def respond(obj,plain=False):
        data=(obj if plain else e.dump(obj)).encode()
        handler.send_response(200)
        handler.send_header('Content-Type','text/plain' if plain else 'application/json')
        handler.send_header('Content-Length',str(len(data)));handler.end_headers();handler.wfile.write(data)
    try:
        url=urllib.parse.urlsplit(handler.path)
        ch=url.path.removeprefix('/im/')
        cfg=read(ch)
        if handler.command=='GET':
            v=urllib.parse.parse_qs(url.query)
            need(ch=='messenger' and v['hub.mode']==['subscribe'] and hmac.compare_digest(v['hub.verify_token'][0],cfg['verify_token']),'verify')
            return respond(v['hub.challenge'][0],True)
        from wire import read_body
        events,out=parse(ch,cfg,handler.headers,read_body(handler))
        with e.db() as c:
            for eid,cmd,target in events:
                if len(cmd)>600:continue
                src=ch+':'+cfg['binding']
                try:response=e.handle(c,uid,src+':'+eid,cmd,live,src)
                except ValueError:response=e.message('請核對成員、格式與用量上限')
                text=response['text'] if response else '已受理過此事件，請查進度'
                if ch=='discord':
                    if len(text.encode('utf-16-le'))>3800:text='預覽或頁面過長，請縮短題目或至 Studio 查閱'
                    out={'type':4,'data':dict(content=text,allowed_mentions=dict(parse=[]))}
                else:q.put_nowait((ch,cfg['binding'],target,text))
        return respond(out)
    except Exception:return handler.finish_code(403)
