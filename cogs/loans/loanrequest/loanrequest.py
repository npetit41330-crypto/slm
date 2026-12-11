import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.loans import create_request


class Loanrequest(commands.Cog):
    @commands.slash_command(description="Demander un prêt")
    async def loanrequest(
        self, ctx,
        montant: discord.Option(int, "Somme voulue", min_value=1000, max_value=10_000_000),
        raison: discord.Option(str, "Pourquoi ?", max_length=200, required=False, default=None),
    ):
        m = settings.money(ctx.guild.id)
        request_id = create_request(ctx.guild.id, ctx.author.id, montant, raison)
        message = embed(f"💼 Demande #{request_id}", f"{ctx.author.mention} cherche **{m(montant)}**.")
        if raison:
            message.add_field(name="Raison", value=raison)
        message.set_footer(text="Faire une offre : /loanoffer")
        await ctx.respond(embed=message)


def setup(bot):
    bot.add_cog(Loanrequest())
