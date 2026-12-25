"""Optional discord.py adapter. No message content intent, no arbitrary chat triggers."""
import asyncio
import re
import aiohttp
import discord
from discord import app_commands as ac

import discord_council as dc
import runtime
from gateway040 import need

NONE=discord.AllowedMentions.none()
MODES={'quick':'快議','roundtable':'圓桌','debate':'辯論','team':'分工','solo':'單席','blind':'盲評'}


def restricted(channel,bot):
    need(isinstance(channel,discord.TextChannel),'Use a text channel')
    need(channel.overwrites_for(channel.guild.default_role).view_channel is False,'Deny View Channel for everyone')
    for member,perm in channel.overwrites.items():
        if perm.view_channel:
            need(member.id in (bot,channel.guild.owner_id) or
                 (isinstance(member,discord.Role) and member.tags and member.tags.bot_id==bot),
                 'Only server owner and Nyx may have explicit access')
    p=channel.permissions_for(channel.guild.me)
    need(p.view_channel and p.send_messages and p.create_public_threads and p.send_messages_in_threads,
         'Check bot permissions')


async def error(i):
    msg='操作未完成，請核對帳號、頻道、席位及 Studio 狀態。已送出的任務請勿重複執行。'
    if i.response.is_done():
        await i.followup.send(msg,ephemeral=True)
    else:
        await i.response.send_message(msg,ephemeral=True)


class Controls(discord.ui.View):
    def __init__(self,bot,sid,thread,live):
        super().__init__(timeout=3600)
        self.bot,self.sid,self.thread,self.live=bot,sid,thread,live

    async def on_error(self,i,exc,item):
        await error(i)

    async def change(self,i,action):
        await i.response.defer(ephemeral=True,thinking=True)
        self.bot.check(i,self.thread)
        args=dict(action=action,version=self.live.get('version',0),guard=self.live.get('guard',0))
        await asyncio.to_thread(dc.snapshot,self.bot.uid,self.sid,args)
        await i.followup.send('已更新，暫停在下一席前生效。',ephemeral=True)

    @discord.ui.button(label='暫停',style=discord.ButtonStyle.secondary)
    async def pause(self,i,b):
        await self.change(i,'pause')

    @discord.ui.button(label='續跑',style=discord.ButtonStyle.success)
    async def resume(self,i,b):
        await self.change(i,'resume')

    @discord.ui.button(label='補充給後續席位',style=discord.ButtonStyle.primary)
    async def note(self,i,b):
        self.bot.check(i,self.thread)
        parent=self
        class Note(discord.ui.Modal,title='送出後分享給所有後續席位'):
            body=discord.ui.TextInput(label='補充資料，請先去識別化',style=discord.TextStyle.paragraph,max_length=1200)
            async def on_submit(self,i):
                await i.response.defer(ephemeral=True,thinking=True)
                parent.bot.check(i,parent.thread)
                need(not dc.observatory.secret.search(self.body.value),'Sensitive input')
                args=dict(action='note',text=self.body.value,share=True,version=parent.live.get('version',0))
                await asyncio.to_thread(dc.snapshot,parent.bot.uid,parent.sid,args)
                await i.followup.send('已交給後續席位。',ephemeral=True)
            async def on_error(self,i,exc):
                await error(i)
        await i.response.send_modal(Note())


class Draft(discord.ui.View):
    def __init__(self,bot,source,code,blind):
        super().__init__(timeout=180)
        self.bot,self.source,self.code,self.blind=bot,source,code,blind
        self.used=False

    async def on_error(self,i,exc,item):
        await error(i)

    async def choose(self,i,start):
        await i.response.defer(ephemeral=True,thinking=True)
        self.bot.check(i)
        need(not self.used,'Used')
        self.used=True
        thread=None
        if start:
            # Use a non-sensitive thread title. Create it before any billable task.
            thread=await i.channel.create_thread(name='Nyx · '+str(i.id),type=discord.ChannelType.public_thread)
            self.bot.check(i)
        msg=await asyncio.to_thread(dc.invoke,self.bot.uid,self.source,i.id,('確認 ' if start else '取消 ')+self.code)
        if start and re.fullmatch('已受理 [0-9a-f]{16}',msg):
            sid=msg.split()[1]
            self.bot.follow(thread,sid,self.blind)
            msg+=' · '+thread.mention
        elif thread:
            await thread.edit(archived=True)
        await i.edit_original_response(content=msg,view=None)
        self.stop()

    @discord.ui.button(label='確認開會',style=discord.ButtonStyle.success)
    async def confirm(self,i,b):
        await self.choose(i,True)

    @discord.ui.button(label='取消草稿',style=discord.ButtonStyle.secondary)
    async def cancel(self,i,b):
        await self.choose(i,False)


class Nyx(discord.Client):
    def __init__(self,cfg,uid,register):
        super().__init__(intents=discord.Intents(guilds=True),allowed_mentions=NONE)
        self.cfg,self.uid,self.register=cfg,uid,register
        self.tree=ac.CommandTree(self)
        self.watchers=set()
        guild=discord.Object(id=cfg['guild'])

        @self.tree.command(name='council',description='Nyx · 預覽議會，確認才送出',guild=guild)
        @ac.describe(topic='議題，最多 1200 字',agents='英文席位名稱，以逗號分隔，單席只填一位',previous='選用：指定前場 Discord ID 追問，須選單席，含摘要共限 1200 字')
        @ac.choices(mode=[ac.Choice(name=label,value=k) for k,label in MODES.items()])
        async def council(i:discord.Interaction,topic:str,mode:str='quick',agents:str=dc.roster.DEFAULT,previous:str=''):
            await i.response.defer(ephemeral=True,thinking=True)
            self.check(i)
            source=f"Discord:{i.guild_id}:{i.channel_id}:{i.id}"
            if previous:
                need(mode=='solo','Choose solo for follow-up')
                cmd=await asyncio.to_thread(dc.follow_up,uid,previous,agents,topic)
            else:
                cmd=dc.command(MODES[mode],agents,topic)
            msg=await asyncio.to_thread(dc.invoke,uid,source,i.id,cmd)
            code=re.search('「確認 ([0-9a-f]{10})」',msg)
            need(code,'Missing draft')
            parts=list(dc.chunks(msg.replace(code.group(0),'下方按鈕')))
            await i.edit_original_response(content=parts[0],allowed_mentions=NONE)
            for part in parts[1:]:
                await i.followup.send(part,ephemeral=True,allowed_mentions=NONE)
            await i.followup.send('議題與發言將送至 Discord 討論串，伺服器管理員可見。確認前請先核對費用。新草稿會取代前一份。',
                view=Draft(self,source,code[1],mode=='blind'),ephemeral=True)

        @self.tree.command(name='reviews',description='查看待處理記憶與決策數量',guild=guild)
        async def reviews(i:discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            self.check(i)
            m,d=await asyncio.to_thread(dc.reviews,uid)
            await i.edit_original_response(content=f'待審記憶 {m} · 決策複審 {d} · 請在 Studio 核對原文。')

        @self.tree.error
        async def failed(i,exc):
            print('Nyx command',type(exc).__name__,flush=True)
            await error(i)

    def check(self,i,thread=None):
        channel=self.get_channel(self.cfg['channel'])
        need(dc.allowed(self.cfg,i.user.id,i.guild_id,i.channel_id if not thread else i.channel.parent_id),'Denied')
        need(i.channel_id==(thread or channel.id) and i.guild.owner_id==i.user.id,'Owner only')
        restricted(channel,self.user.id)

    async def setup_hook(self):
        self.hook=discord.Webhook.from_url(self.cfg['hook'],session=self.web)
        hook=await self.hook.fetch()
        need(hook.channel_id==self.cfg['channel'] and hook.guild_id==self.cfg['guild'],'Wrong webhook')
        if self.register:
            guild=discord.Object(id=self.cfg['guild'])
            existing=await self.tree.fetch_commands(guild=guild)
            need(all(x.name in ('council','reviews') and x.type==discord.AppCommandType.chat_input for x in existing),'Use a dedicated Discord app')
            await self.tree.sync(guild=guild)

    async def on_ready(self):
        print('Nyx connected ·',runtime.mode,flush=True)
        if not hasattr(self,'review_task') or self.review_task.done():
            self.review_task=asyncio.create_task(self.notify_reviews())
            self.watchers.add(self.review_task)
            self.review_task.add_done_callback(self.watchers.discard)

    async def notify_reviews(self):
        last=None
        while not self.is_closed():
            try:
                await self.wait_until_ready()
                channel=self.get_channel(self.cfg['channel'])
                restricted(channel,self.user.id)
                need(channel.guild.owner_id==self.cfg['owner'],'Owner mismatch')
                counts=await asyncio.to_thread(dc.reviews,self.uid)
                if counts!=last and any(counts):
                    await channel.send(f'Nyx · 待審記憶 {counts[0]} · 決策複審 {counts[1]} · 請至 Studio 核對。')
                last=counts
            except Exception as exc:
                print('Nyx review check',type(exc).__name__,flush=True)
            await asyncio.sleep(300)

    def follow(self,thread,sid,blind):
        task=asyncio.create_task(self.publish(thread,sid,blind))
        self.watchers.add(task)
        task.add_done_callback(self.watchers.discard)

    async def publish(self,thread,sid,blind):
        sent=0
        last=None
        card=None
        seats={}
        try:
            while not self.is_closed():
                await self.wait_until_ready()
                parent=self.get_channel(self.cfg['channel'])
                restricted(parent,self.user.id)
                need(parent.guild.owner_id==self.cfg['owner'],'Owner changed')
                panel=await asyncio.to_thread(dc.snapshot,self.uid,sid)
                live=panel['live']
                active=panel['state'] in ('calling','queued')
                turns=panel['turns']
                if not blind or panel['state']=='done':
                    for name,body,_ in turns[sent:]:
                        restricted(self.get_channel(self.cfg['channel']),self.user.id)
                        index=seats.setdefault(name,len(seats))
                        avatar=f'https://weizhe0422.github.io/synedria/seat-{index%8}.png'
                        safe='[疑似敏感內容，請於 Studio 查閱]' if dc.observatory.secret.search(body) else body
                        for part in dc.chunks(safe):
                            await self.hook.send(f'**{sent+1}/{panel["total"]}** · '+part,
                                username='Nyx · '+name,avatar_url=avatar,thread=thread,
                                allowed_mentions=NONE,suppress_embeds=True,wait=True)
                        sent+=1
                state=(panel['state'],panel['status'],live.get('version'),len(turns))
                if state!=last:
                    view=Controls(self,sid,thread.id,live) if active else None
                    if view and blind:
                        view.remove_item(view.note)
                    label='已暫停' if live.get('paused') else panel['state']
                    if blind and active:label+=' · 盲評完成後公布'
                    content=f'Nyx · {sid} · {len(turns)}/{panel["total"]} · {label}'
                    if card:await card.edit(content=content,view=view)
                    else:card=await thread.send(content,view=view)
                    last=state
                if not active:
                    await thread.send('會議狀態：'+panel['state']+'。請至 Studio 查看報告與核准決策。')
                    return
                await asyncio.sleep(1.5)
        except Exception as exc:
            print('Nyx delivery stopped',sid,type(exc).__name__,'Check Studio. No model retry.',flush=True)
            try:await thread.send('同步中斷，請在 Studio 查閱。請勿重複開會。')
            except Exception:pass


async def run(cfg,uid,register,stop):
    async with aiohttp.ClientSession() as web, Nyx(cfg,uid,register) as bot:
        bot.web=web
        client=asyncio.create_task(bot.start(cfg['token']))
        try:
            while not stop.is_set() and not client.done():
                await asyncio.sleep(.4)
            if client.done():await client
        finally:
            for task in list(bot.watchers):task.cancel()
            await bot.close()
            if not client.done():client.cancel()
            await asyncio.gather(client,*bot.watchers,return_exceptions=True)
