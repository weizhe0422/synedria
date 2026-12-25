"""Optional SDK tests. No HTTP requests or bot login."""
import asyncio
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, MagicMock, patch
try:
    import discord
except ModuleNotFoundError:
    discord=None
if discord:
    import nyx_gateway as nyx


@unittest.skipUnless(discord,'Install discord.py for transport tests')
class DiscordSDK(unittest.IsolatedAsyncioTestCase):
    async def test_registration(self):
        async with nyx.Nyx({'guild':123},'local-owner',False) as bot:
            cmds=bot.tree.get_commands(guild=discord.Object(id=123))
            self.assertEqual([x.name for x in cmds],['council','reviews'])
            self.assertEqual([x.name for x in cmds[0].parameters],['topic','mode','agents','previous'])
            self.assertFalse(bot.intents.message_content)

    async def test_private(self):
        ch=MagicMock(spec=discord.TextChannel)
        ch.guild=Obj(default_role=1,owner_id=2,me=3)
        ch.overwrites_for.return_value=Obj(view_channel=False)
        ch.overwrites={}
        nyx.restricted(ch,3)
        ch.overwrites={discord.Object(id=88):Obj(view_channel=True)}
        with self.assertRaises(ValueError):nyx.restricted(ch,3)
        ch.overwrites={}
        ch.overwrites_for.return_value=Obj(view_channel=None)
        with self.assertRaises(ValueError):nyx.restricted(ch,3)

    async def test_one_click(self):
        bot=MagicMock()
        view=nyx.Draft(bot,'Discord:1:2:3','abc',False)
        i=AsyncMock()
        i.id=1
        i.channel.create_thread.return_value=Obj(mention='test')
        with patch.object(nyx.dc,'invoke',return_value='已受理 1234567890abcdef') as invoke:
            await view.confirm.callback(i)
            with self.assertRaises(ValueError):await view.confirm.callback(i)
            invoke.assert_called_once()
            bot.follow.assert_called_once()
            i.channel.create_thread.assert_awaited_once()

    async def deliver(self,blind,failed=False):
        bot=MagicMock()
        bot.cfg={'owner':123,'channel':12}
        bot.get_channel.return_value.guild.owner_id=123
        bot.user.id=44
        bot.is_closed.return_value=False
        bot.wait_until_ready=AsyncMock()
        bot.hook.send=AsyncMock(side_effect=OSError if failed else None)
        thread=AsyncMock()
        thread.id=2345
        turns=[('Claude','One',0),('Codex','Two @everyone',1)]
        states=[dict(state='calling',turns=turns[:1],live={},status='next',total=2),
                dict(state='done',turns=turns,live={},status='ok',total=2)]
        async def tick(*args):
            self.assertEqual(bot.hook.send.await_count,0 if blind else 1)
        with patch.object(nyx,'restricted'),patch.object(nyx.dc,'snapshot',side_effect=states),patch.object(asyncio,'sleep',tick):
            await nyx.Nyx.publish(bot,thread,'test',blind)
        calls=bot.hook.send.await_args_list
        self.assertEqual(len(calls),1 if failed else 2)
        for call in calls:
            self.assertIs(call.kwargs['thread'],thread)
            self.assertFalse(call.kwargs['allowed_mentions'].everyone)
        if not failed:
            self.assertNotEqual(calls[0].kwargs['avatar_url'],calls[1].kwargs['avatar_url'])
            self.assertEqual(calls[1].kwargs['username'],'Nyx · Codex')

    async def test_delivery(self):await self.deliver(False)
    async def test_blind(self):await self.deliver(True)
    async def test_failure(self):await self.deliver(False,True)
