import discord
from discord.ext import commands

from utils.moderation import check_target, staff_only


class Ban(commands.Cog):
    @commands.command()
    @staff_only()
    async def ban(self, ctx, membre: discord.Member, *, raison: str = None):
        """Bannit un membre"""
        check_target(ctx, membre)
        await membre.ban(reason=raison or f"Ban par {ctx.author}")
        await ctx.send(f"⛔ {membre.mention} a été banni. Raison : {raison or 'non précisée'}")


def setup(bot):
    bot.add_cog(Ban())
