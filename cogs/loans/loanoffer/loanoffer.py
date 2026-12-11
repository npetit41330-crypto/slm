import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.loans import create_offer


class Loanoffer(commands.Cog):
    @commands.slash_command(description="Faire une offre sur une demande")
    async def loanoffer(
        self, ctx,
        request_id: discord.Option(int, "Numéro de la demande"),
        taux: discord.Option(float, "Intérêt en %", min_value=0, max_value=100),
        jours: discord.Option(int, "Durée en jours", min_value=1, max_value=30),
    ):
        offer_id = create_offer(ctx.guild.id, settings.money(ctx.guild.id), request_id, ctx.author.id, taux, jours)
        await ctx.respond(embed=embed(f"✅ Offre #{offer_id}", f"Demande #{request_id} : {taux:g}% sur {jours} "
                                      "jour(s). L'emprunteur la voit avec `/myrequest`."))


def setup(bot):
    bot.add_cog(Loanoffer())
