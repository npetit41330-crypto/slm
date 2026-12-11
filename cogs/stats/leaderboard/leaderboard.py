import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import UserError, embed
from utils.ranking import ranking


class Leaderboard(commands.Cog):
    @commands.command(aliases=["lb", "top"])
    async def leaderboard(self, ctx):
        """Top 10 des plus riches et ton rang"""
        m = settings.money(ctx.guild.id)
        lines = await ranking(ctx.bot, ctx.guild.id, "wallet + bank", m, 10)
        if not lines:
            raise UserError("Aucun joueur pour l'instant.")
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            pass
        total = acc["wallet"] + acc["bank"]
        position = database.query("SELECT COUNT(*) + 1 AS n FROM accounts WHERE guild_id = ? AND wallet + bank > ?",
                                  ctx.guild.id, total)[0]["n"]
        message = embed("🏆 Les plus riches", "\n".join(lines), discord.Color.gold())
        message.set_footer(text=f"Ta place : #{position} avec {m(total)}")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Leaderboard())
