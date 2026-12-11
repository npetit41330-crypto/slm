from discord.ext import commands

from utils import database, settings
from utils.shop import key_of, sell_item


class Sell(commands.Cog):
    @commands.command(aliases=["vendre"])
    async def sell(self, ctx, *, objet: str):
        """Vendre un objet à 50% de son prix"""
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            text = sell_item(acc, key_of(objet), settings.money(ctx.guild.id))
        await ctx.send(text)


def setup(bot):
    bot.add_cog(Sell())
