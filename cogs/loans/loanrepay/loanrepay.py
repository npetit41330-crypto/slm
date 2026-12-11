import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.loans import repay


class Loanrepay(commands.Cog):
    @commands.slash_command(description="Rembourser un prêt")
    async def loanrepay(self, ctx, loan_id: discord.Option(int, "Numéro du prêt")):
        text = repay(ctx.guild.id, settings.money(ctx.guild.id), loan_id, ctx.author.id)
        await ctx.respond(embed=embed(description=text, color=discord.Color.green()))


def setup(bot):
    bot.add_cog(Loanrepay())
