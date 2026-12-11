from discord.ext import commands

from utils import database
from utils.shop import key_of, use_item


class Use(commands.Cog):
    @commands.command(aliases=["utiliser"])
    async def use(self, ctx, *, objet: str):
        """Utiliser un consommable"""
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            text = use_item(acc, key_of(objet))
        await ctx.send(text)


def setup(bot):
    bot.add_cog(Use())
