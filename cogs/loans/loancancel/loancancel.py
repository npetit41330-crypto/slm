import discord
from discord.ext import commands

from utils.helpers import embed
from utils.loans import cancel_request


class Loancancel(commands.Cog):
    @commands.slash_command(description="Annuler une de tes demandes")
    async def loancancel(self, ctx, request_id: discord.Option(int, "Numéro de la demande")):
        cancel_request(ctx.guild.id, request_id, ctx.author.id)
        await ctx.respond(embed=embed(description=f"🗑️ Demande #{request_id} annulée."))


def setup(bot):
    bot.add_cog(Loancancel())
