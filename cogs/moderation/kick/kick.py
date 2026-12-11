import discord
from discord.ext import commands

from utils.moderation import check_target, staff_only


class Kick(commands.Cog):
    @commands.command()
    @staff_only()
    async def kick(self, ctx, membre: discord.Member, *, raison: str = None):
        """Expulse un membre"""
        check_target(ctx, membre)
        await membre.kick(reason=raison or f"Kick par {ctx.author}")
        await ctx.send(f"👢 {membre.mention} a été expulsé. Raison : {raison or 'non précisée'}")


def setup(bot):
    bot.add_cog(Kick())
