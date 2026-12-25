"""Owner-only Discord Gateway. The Studio worker alone executes model calls."""
import asyncio
import getpass
import json
import os
import re

import engine as e
import followup
import gateway040 as g
import manager
import observatory
import roster
import runtime
import session
from gateway040 import need


def settings(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_uid == os.getuid()
         and not path.stat().st_mode & 0o077, 'Run synedria discord-setup or fix private file permissions')
    return validate(json.loads(path.read_text()))


def validate(cfg):
    for key in ('guild','channel','owner'):
        need(re.fullmatch(r'[1-9][0-9]{14,19}',str(cfg[key])), 'Invalid Discord ID')
        cfg[key]=int(cfg[key])
    need(re.fullmatch(r'https://discord\.com/api/webhooks/[0-9]{15,20}/[A-Za-z0-9_.-]{40,}',cfg['hook']), 'Invalid Discord webhook URL')
    need(re.fullmatch(r'[A-Za-z0-9_.-]{40,}',cfg['token']), 'Invalid bot token')
    need(cfg['project']==e.P,'Reconfigure for this project')
    return cfg


def configure():
    need(os.isatty(0),'Use a private terminal')
    cfg=dict(project=e.P,guild=input('Server ID › ').strip(),channel=input('Restricted text channel ID › ').strip(),
             owner=input('Your Discord user ID › ').strip(),token=getpass.getpass('Nyx bot token › ').strip(),
             hook=getpass.getpass('Channel webhook URL › ').strip())
    validate(cfg)
    need(input('Discord receives meeting content. Dedicated bot and private channel only. Type LINK › ')=='LINK','Cancelled')
    manager.save(runtime.private/'nyx.json',json.dumps(cfg).encode())
    print('Linked locally. Run synedria discord --register for simulated meetings.')


def allowed(cfg,user,guild,channel):
    return (user,guild,channel)==(cfg['owner'],cfg['guild'],cfg['channel'])


def chunks(text):
    # At most 1700 UTF-16 units, leaving room for a turn label.
    while text:
        size=0
        for i,c in enumerate(text):
            size+=1+(ord(c)>65535)
            if size>1700:
                break
        else:
            yield text
            return
        yield text[:i]
        text=text[i:]


def command(mode,names,topic):
    need(mode in e.teams.TYPES,'Invalid mode')
    names=','.join(roster.ident(n.strip()) for n in names.replace('，',',').split(','))
    need(0<len(topic.strip())<=1200 and not observatory.secret.search(topic),'Check input length and secrets')
    return f'{mode} @{names} {topic.strip()}'


def invoke(uid,source,event,text):
    with e.db() as c:
        reply=e.handle(c,uid,'nyx:'+str(event),text,True,source,budget='none')
        need(reply,'Duplicate interaction')
        return reply['text']


def snapshot(uid,sid,action=None):
    with e.db() as c:
        owner=g.owner(c,runtime.identity(uid),uid)
        if action:
            return session.control(c,e.P,owner,dict(action,id=sid))
        return session.panel(c,e.P,owner,sid)


def reviews(uid):
    with e.db() as c:
        owner=g.owner(c,runtime.identity(uid),uid)
        count=c.execute("select count(*) from memories where project=? and status='candidate'",(e.P,)).fetchone()[0]
        return count,len(followup.queue(c,e.P,owner))


def service(uid,register):
    try:
        import discord
        from nyx_gateway import run
    except ImportError as err:
        raise ValueError('Install discord.py==2.7.1 into the Synedria Python environment') from err
    cfg=settings(runtime.private/'nyx.json')
    def serve(stop):
        try:
            asyncio.run(run(cfg,uid,register,stop))
        except Exception as err:
            print('Nyx stopped:',type(err).__name__,'Check credentials, guild and permissions.',flush=True)
        finally:
            stop.set()
    return serve


def follow_up(uid,sid,agent,question):
    need(re.fullmatch('[a-f0-9]{16}',sid),'Invalid meeting')
    roster.ident(agent)
    with e.db() as c:
        owner=g.owner(c,runtime.identity(uid),uid)
        state,_,_,topic=session.load(c,e.P,owner,sid)
        need(state=='done','Meeting not complete')
        cfg,rows=e.k.current(c,sid)
        need(cfg.get('source')=='Discord','Use Studio for other meetings')
        return command('單席',agent,question+e.handoff(topic,sid,rows[-1][2]))
