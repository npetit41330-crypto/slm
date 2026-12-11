import asyncio
import random

import discord
from discord.ext import commands

from utils import database, settings
from utils.config import CRASH_PRESTIGE
from utils.games import place_bet, settle
from utils.helpers import OwnedView, UserError, embed


class CrashView(OwnedView):
    def __init__(self, guild_id, owner_id, m, bet, info):
        super().__init__(owner_id, timeout=None)
        self.guild_id, self.m, self.bet, self.info = guild_id, m, bet, info
        self.multi = 1.0
        self.result = None

    def running(self):
        message = embed("🚀 Crash", f"Multiplicateur : **x{self.multi:.2f}**\n"
                                    f"Gain possible : **{self.m(int(self.bet * self.multi))}**")
        message.set_footer(text=f"Mise : {self.m(self.bet)} • {self.info}")
        return message

    @discord.ui.button(label="Retirer", style=discord.ButtonStyle.success, emoji="💰")
    async def cashout(self, button, interaction):
        if self.done:
            return await interaction.response.defer()
        self.done = True
        self.stop()
        self.result = settle(self.guild_id, self.owner_id, self.m, self.bet, int(self.bet * self.multi),
                             "🚀 Retiré à temps", f"Multiplicateur : **x{self.multi:.2f}**", self.info)
        await interaction.response.edit_message(embed=self.result, view=None)

    async def run(self, message):
        crash_point = round(random.uniform(1.1, 10.0), 2)
        while not self.done:
            await asyncio.sleep(1)
            if self.done:
                break
            step = round(self.multi + random.uniform(0.05, 0.3), 2)
            if step >= crash_point:
                # Aucun await entre ici et done=True : impossible de retirer après le crash.
                self.done = True
                self.stop()
                self.result = settle(self.guild_id, self.owner_id, self.m, self.bet, 0, "💥 CRASH",
                                     f"Crash à **x{crash_point:.2f}**", self.info)
                break
            self.multi = step
            try:
                await message.edit(embed=self.running())
            except discord.HTTPException:
                pass
        # Dernière écriture : une mise à jour en retard ne doit pas masquer le résultat.
        await message.edit(embed=self.result, view=None)


class Crash(commands.Cog):
    @commands.command()
    async def crash(self, ctx, mise: str):
        """Retire avant le crash (Prestige 1, 5 par jour)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            if acc["prestige"] < CRASH_PRESTIGE:
                raise UserError(f"Crash demande le Prestige {CRASH_PRESTIGE} (`&prestige`).")
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "crash", mise, 100)
        view = CrashView(ctx.guild.id, ctx.author.id, m, bet, info)
        message = await ctx.send(embed=view.running(), view=view)
        await view.run(message)


def setup(bot):
    bot.add_cog(Crash())
