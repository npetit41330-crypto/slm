import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.loans import accept_offer


class Loanaccept(commands.Cog):
    @commands.slash_command(description="Accepter une offre de prêt")
    async def loanaccept(self, ctx, offer_id: discord.Option(int, "Numéro de l'offre")):
        text = accept_offer(ctx.guild.id, settings.money(ctx.guild.id), offer_id, ctx.author.id)
        await ctx.respond(embed=embed(description=text, color=discord.Color.green()))


def setup(bot):
    bot.add_cog(Loanaccept())
