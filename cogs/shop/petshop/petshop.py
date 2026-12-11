from discord.ext import commands

from utils import database, settings
from utils.shop import Catalog, buy_pet, key_of, pet_categories


class Petshop(commands.Cog):
    @commands.command(aliases=["bpet", "pets"])
    async def petshop(self, ctx, *, nom: str = None):
        """Voir les pets ou en adopter un"""
        m = settings.money(ctx.guild.id)
        if nom is None:
            view = Catalog(ctx.guild.id, ctx.author.id, m, "🐾 Animalerie", pet_categories(m), buy_pet)
            return await ctx.send(embed=view.page(), view=view)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            text = buy_pet(acc, key_of(nom), m)
        await ctx.send(text)


def setup(bot):
    bot.add_cog(Petshop())
