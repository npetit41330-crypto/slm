import discord
from discord.ext import commands

from utils import settings
from utils.helpers import UserError, embed
from utils.ranking import ranking


class Richest(commands.Cog):
    @commands.command(aliases=["rich"])
    async def richest(self, ctx):
        """Le joueur le plus riche"""
        lines = await ranking(ctx.bot, ctx.guild.id, "wallet + bank", settings.money(ctx.guild.id), 1)
        if not lines:
            raise UserError("Aucun joueur pour l'instant.")
        await ctx.send(embed=embed("👑 Le plus riche", lines[0], discord.Color.gold()))


def setup(bot):
    bot.add_cog(Richest())
