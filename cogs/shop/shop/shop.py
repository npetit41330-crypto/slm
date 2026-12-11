from discord.ext import commands

from utils import settings
from utils.shop import Catalog, buy_item, shop_categories


class Shop(commands.Cog):
    @commands.command(aliases=["store"])
    async def shop(self, ctx):
        """Voir la boutique"""
        view = Catalog(ctx.guild.id, ctx.author.id, settings.money(ctx.guild.id), "🛒 Boutique",
                       shop_categories(), buy_item)
        await ctx.send(embed=view.page(), view=view)


def setup(bot):
    bot.add_cog(Shop())
