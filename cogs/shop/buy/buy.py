from discord.ext import commands

from utils import database, settings
from utils.shop import buy_item, key_of


class Buy(commands.Cog):
    @commands.command(aliases=["acheter"])
    async def buy(self, ctx, *, objet: str):
        """Acheter un objet : &buy boost 2x 3"""
        words = objet.split()
        quantity = 1
        if len(words) > 1 and words[-1].isdecimal():
            quantity = int(words.pop())
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            text = buy_item(acc, key_of(" ".join(words)), settings.money(ctx.guild.id), quantity)
        await ctx.send(text)


def setup(bot):
    bot.add_cog(Buy())
