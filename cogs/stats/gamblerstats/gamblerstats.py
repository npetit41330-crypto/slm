import discord
from discord.ext import commands

from utils import settings
from utils.helpers import embed
from utils.ranking import ranking


class Gamblerstats(commands.Cog):
    @commands.command(aliases=["gstats"])
    async def gamblerstats(self, ctx):
        """Top joueurs, gagnants et dépensiers"""
        m = settings.money(ctx.guild.id)
        message = embed("🎲 Statistiques des joueurs", color=discord.Color.purple())
        for title, column, render in (("🎰 Parties", "games_played", str), ("💰 Gains", "total_earned", m),
                                      ("💸 Dépenses", "total_spent", m)):
            lines = await ranking(ctx.bot, ctx.guild.id, column, render)
            if lines:
                message.add_field(name=title, value="\n".join(lines), inline=False)
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Gamblerstats())
