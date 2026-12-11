import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.ranking import totals


class Serverstats(commands.Cog):
    @commands.command(aliases=["sstats"])
    async def serverstats(self, ctx):
        """Statistiques de l'économie de ce serveur"""
        row = totals(ctx.guild.id)
        message = embed(f"🌍 Économie de {ctx.guild.name}", color=discord.Color.green())
        message.add_field(name="Argent total", value=settings.money(ctx.guild.id)(row["money"]))
        message.add_field(name="Joueurs", value=str(row["players"]))
        message.add_field(name="Parties", value=str(row["games"]))
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Serverstats())
