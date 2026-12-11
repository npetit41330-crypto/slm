import random

from discord.ext import commands

from utils import database, settings
from utils.economy import gain, result, start_cooldown

BEGS = ["Un passant généreux t'a aidé.", "Tu as trouvé des billets par terre.",
        "Un touriste t'a laissé un pourboire."]


class Beg(commands.Cog):
    @commands.command(aliases=["bg"])
    async def beg(self, ctx):
        """Mendier (toutes les 30 min)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            start_cooldown(acc, "beg")
            amount, details = gain(acc, random.randint(500, 2000), "beg")
        await ctx.send(embed=result(m, "🤲 Mendicité", f"{random.choice(BEGS)}\n**+{m(amount)}**", acc, details))


def setup(bot):
    bot.add_cog(Beg())
