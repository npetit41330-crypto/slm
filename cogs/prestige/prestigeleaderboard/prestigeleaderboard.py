import discord
from discord.ext import commands

from utils import database
from utils.helpers import UserError, embed, user_name


class Prestigeleaderboard(commands.Cog):
    @commands.command(aliases=["plb"])
    async def prestigeleaderboard(self, ctx):
        """Classement des prestiges"""
        rows = database.query("SELECT user_id, prestige FROM accounts WHERE guild_id = ? AND prestige > 0 "
                              "ORDER BY prestige DESC LIMIT 10", ctx.guild.id)
        if not rows:
            raise UserError("Personne n'a encore fait de prestige sur ce serveur.")
        lines = [f"`#{i}` **{await user_name(ctx.bot, r['user_id'])}** — Prestige {r['prestige']}"
                 for i, r in enumerate(rows, 1)]
        await ctx.send(embed=embed("⭐ Classement des prestiges", "\n".join(lines), discord.Color.gold()))


def setup(bot):
    bot.add_cog(Prestigeleaderboard())
