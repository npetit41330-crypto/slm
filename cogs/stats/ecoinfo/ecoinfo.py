import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.ranking import totals


class Ecoinfo(commands.Cog):
    @commands.slash_command(description="Informations sur le bot")
    async def ecoinfo(self, ctx):
        row = totals(ctx.guild.id)
        message = embed("ℹ️ Informations", "Économie, mini-jeux, pets, prestige, crypto et prêts.",
                        discord.Color.green())
        message.add_field(name="Joueurs", value=str(row["players"]))
        message.add_field(name="Argent en circulation", value=settings.money(ctx.guild.id)(row["money"]))
        message.add_field(name="Serveurs", value=str(len(ctx.bot.guilds)))
        await ctx.respond(embed=message)


def setup(bot):
    bot.add_cog(Ecoinfo())
